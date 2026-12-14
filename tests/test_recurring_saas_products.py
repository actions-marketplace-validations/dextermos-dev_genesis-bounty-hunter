import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from tools.live_x402_api_server import create_fastapi_app


class TestRecurringSaasProducts(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmpdir.name) / "test_saas.sqlite")
        os.environ["GENESIS_SAAS_DB_PATH"] = self.db_path
        self.app = create_fastapi_app(verify_onchain=False)
        self.client = TestClient(self.app)

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_01_zero_kyc_key_activation_and_token_guard_loop_breaker(self):
        act = self.client.post(
            "/api/v1/billing/activate-key",
            json={"plan": "token_guard_pro", "tx_hash": "0x" + "1" * 64},
        )
        self.assertEqual(act.status_code, 200)
        api_key = act.json()["api_key"]
        self.assertTrue(api_key.startswith("gns_live_"))

        # HTML compression + credit consumption via X-Genesis-Key
        html_payload = "<html><body><div>Hello    world</div><script>evil()</script></body></html>"
        r1 = self.client.post(
            "/api/v1/guard/compress-and-protect",
            json={"content": html_payload, "session_id": "s1", "max_loop_repeats": 3},
            headers={"X-Genesis-Key": api_key},
        )
        self.assertEqual(r1.status_code, 200)
        body1 = r1.json()
        self.assertTrue(body1["data"]["ok"])
        self.assertEqual(body1["data"]["action"], "ALLOW")
        self.assertGreater(body1["data"]["tokens_saved"], 0)
        self.assertEqual(body1["credits_remaining"], 49999)

        # Trigger infinite loop circuit breaker on 3rd identical call
        self.client.post(
            "/api/v1/guard/compress-and-protect",
            json={"content": html_payload, "session_id": "s1", "max_loop_repeats": 3},
            headers={"X-Genesis-Key": api_key},
        )
        r3 = self.client.post(
            "/api/v1/guard/compress-and-protect",
            json={"content": html_payload, "session_id": "s1", "max_loop_repeats": 3},
            headers={"X-Genesis-Key": api_key},
        )
        self.assertEqual(r3.status_code, 200)
        self.assertEqual(r3.json()["data"]["action"], "HALT_LOOP")
        self.assertEqual(r3.json()["data"]["halt_reason"], "infinite_loop_detected")

    def test_02_webhook_relay_dlq_and_replay(self):
        act = self.client.post(
            "/api/v1/billing/activate-key",
            json={"plan": "webhook_relay_pro", "tx_hash": "0x" + "2" * 64},
        )
        api_key = act.json()["api_key"]

        reg = self.client.post(
            "/api/v1/webhooks/register",
            json={"target_url": "https://example.org/hook"},
            headers={"X-Genesis-Key": api_key},
        )
        self.assertEqual(reg.status_code, 200)
        eid = reg.json()["data"]["endpoint_id"]

        # First delivery fails (503) -> stored in DLQ
        fail_resp = MagicMock()
        fail_resp.status_code = 503
        with patch("products.recurring_saas.webhook_relay.requests.post", return_value=fail_resp):
            ing = self.client.post(f"/api/v1/webhooks/ingest/{eid}", json={"event": "paid"})
            self.assertEqual(ing.status_code, 200)
            self.assertEqual(ing.json()["status"], "DLQ_PENDING_RETRY")
            dlv_id = ing.json()["delivery_id"]

        dlq = self.client.get(f"/api/v1/webhooks/dlq/{eid}").json()
        self.assertEqual(dlq["dlq_count"], 1)
        self.assertEqual(dlq["items"][0]["delivery_id"], dlv_id)

        # Replay succeeds (200) -> removed from DLQ
        ok_resp = MagicMock()
        ok_resp.status_code = 200
        with patch("products.recurring_saas.webhook_relay.requests.post", return_value=ok_resp):
            rep = self.client.post(f"/api/v1/webhooks/replay/{dlv_id}")
            self.assertEqual(rep.status_code, 200)
            self.assertTrue(rep.json()["ok"])
            self.assertEqual(rep.json()["status"], "DELIVERED")

        dlq_after = self.client.get(f"/api/v1/webhooks/dlq/{eid}").json()
        self.assertEqual(dlq_after["dlq_count"], 0)

    def test_03_pre_pr_security_harness(self):
        act = self.client.post(
            "/api/v1/billing/activate-key",
            json={"plan": "pr_harness_pro", "tx_hash": "0x" + "3" * 64},
        )
        api_key = act.json()["api_key"]

        bad_diff = "\n".join(
            [
                "+++ b/src/config.py",
                "+AWS_KEY = 'AKIA1234567890ABCDEF'",
                "+subprocess.run(cmd, shell=True)",
            ]
        )
        r_bad = self.client.post(
            "/api/v1/harness/audit-pr",
            json={"diff": bad_diff},
            headers={"X-Genesis-Key": api_key},
        )
        self.assertEqual(r_bad.status_code, 200)
        self.assertEqual(r_bad.json()["data"]["verdict"], "BLOCK")
        self.assertGreaterEqual(r_bad.json()["data"]["findings_count"], 2)
        self.assertIn("BLOCK", r_bad.json()["data"]["pr_comment_markdown"])

        clean_diff = "+++ b/src/math.py\n+def add(a, b):\n+    return a + b\n"
        r_ok = self.client.post(
            "/api/v1/harness/audit-pr",
            json={"diff": clean_diff},
            headers={"X-Genesis-Key": api_key},
        )
        self.assertEqual(r_ok.status_code, 200)
        self.assertEqual(r_ok.json()["data"]["verdict"], "PASS")

    def test_04_saas_wedge_trial_quota_is_8_per_day(self):
        headers = {"X-Forwarded-For": "203.0.113.77"}
        for idx in range(8):
            r = self.client.post(
                "/api/v1/harness/audit-pr?trial=1",
                json={"diff": f"+++ b/f{idx}.py\n+x = {idx}\n"},
                headers=headers,
            )
            self.assertEqual(r.status_code, 200, f"Trial call {idx+1}/8 should succeed")
            self.assertEqual(r.json().get("trial_remaining_today"), 7 - idx)

        r9 = self.client.post(
            "/api/v1/harness/audit-pr?trial=1",
            json={"diff": "+++ b/f9.py\n+x = 9\n"},
            headers=headers,
        )
        self.assertEqual(r9.status_code, 402)

    def test_05_team_and_pro_packs_credits_and_checkout(self):
        t5 = self.client.post(
            "/api/v1/billing/activate-key",
            json={"plan": "team_5k", "tx_hash": "0x" + "5" * 64},
        )
        self.assertEqual(t5.status_code, 200)
        self.assertEqual(t5.json()["credits_remaining"], 5000)

        p25 = self.client.post(
            "/api/v1/billing/activate-key",
            json={"plan": "pro_25k", "tx_hash": "0x" + "6" * 64},
        )
        self.assertEqual(p25.status_code, 200)
        self.assertEqual(p25.json()["credits_remaining"], 25000)

        home = self.client.get("/", headers={"Accept": "text/html"})
        self.assertEqual(home.status_code, 200)
        self.assertIn("Team 5K", home.text)
        self.assertIn("activatePack()", home.text)


if __name__ == "__main__":
    unittest.main()
