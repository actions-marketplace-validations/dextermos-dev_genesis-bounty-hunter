"""
Tests unitarios para CryptoOpportunityHunterAgent (Agente 11).
"""

import os
import sys
import tempfile
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

from agents import (
    AuthorizationLevel,
    ClassificationStatus,
    CryptoOpportunity,
    CryptoOpportunityHunterAgent,
    OpportunityCategory,
    OpportunityScoreBreakdown,
)
from constants.wallets import BASE_SETTLEMENT_WALLET, SOLANA_SETTLEMENT_WALLET
from tools.onchain_balance_reader import OnChainBalanceReader
from tools.polymarket_paper_trader import PolymarketPaperTrader
from tools.social_tracker import SocialTrackerTool


class TestCryptoOpportunityHunter(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp_dir.name, "test_hunter.sqlite")
        self.agent = CryptoOpportunityHunterAgent(db_path=self.db_path)

    def tearDown(self):
        self.tmp_dir.cleanup()

    def _good_breakdown(self) -> OpportunityScoreBreakdown:
        return OpportunityScoreBreakdown(
            expected_profitability=22.0,
            security=23.0,
            project_reliability=13.0,
            reward_probability=13.0,
            cost_efficiency=9.0,
            execution_ease=8.0,
        )

    def test_wallets_match_ssot(self):
        wallets = self.agent.get_registered_wallets()
        self.assertEqual(wallets["base"], BASE_SETTLEMENT_WALLET)
        self.assertEqual(wallets["ethereum"], BASE_SETTLEMENT_WALLET)
        self.assertEqual(wallets["solana"], SOLANA_SETTLEMENT_WALLET)

    def test_ev_calculation_and_uncertainty(self):
        opp_known = CryptoOpportunity(
            opportunity_id="opp-ev-1",
            title="Base Ecosystem Dev Grant",
            category=OpportunityCategory.GITHUB_DEV,
            network="base",
            source_url="https://github.com/base-org/example/issues/1",
            reward_probability=0.9,
            net_reward_value=100.0,
            required_capital=0.0,
            estimated_gas=0.05,
            fees=0.0,
            expected_risk_loss=1.0,
        )
        ev, uncertain, total_cost = self.agent.calculate_ev(opp_known)
        self.assertFalse(uncertain)
        self.assertEqual(total_cost, 0.05)
        self.assertAlmostEqual(ev, 88.95, places=2)

        opp_unknown = CryptoOpportunity(
            opportunity_id="opp-ev-2",
            title="Early Testnet",
            category=OpportunityCategory.TESTNET,
            network="base",
            source_url="https://example.org/testnet",
        )
        ev2, uncertain2, _ = self.agent.calculate_ev(opp_unknown)
        self.assertIsNone(ev2)
        self.assertTrue(uncertain2)

    def test_blocks_kyc_leverage_and_lotteries(self):
        base_kwargs = {
            "title": "Test Opp",
            "category": OpportunityCategory.DEFI,
            "network": "base",
            "source_url": "https://example.org",
            "reward_probability": 0.95,
            "net_reward_value": 50.0,
        }

        kyc_opp = CryptoOpportunity(opportunity_id="kyc-1", requires_kyc=True, **base_kwargs)
        res_kyc = self.agent.evaluate_opportunity(kyc_opp, self._good_breakdown())
        self.assertFalse(res_kyc.approved)
        self.assertEqual(res_kyc.authorization_level, int(AuthorizationLevel.PROHIBITED))

        lev_opp = CryptoOpportunity(opportunity_id="lev-1", uses_leverage=True, **base_kwargs)
        res_lev = self.agent.evaluate_opportunity(lev_opp, self._good_breakdown())
        self.assertFalse(res_lev.approved)
        self.assertEqual(res_lev.authorization_level, int(AuthorizationLevel.PROHIBITED))

        lot_opp = CryptoOpportunity(opportunity_id="lot-1", is_lottery=True, **base_kwargs)
        res_lot = self.agent.evaluate_opportunity(lot_opp, self._good_breakdown())
        self.assertFalse(res_lot.approved)

    def test_capital_5_percent_limit_and_missing_execution_infra(self):
        # Capital total 80 EUR -> 5% = 4 EUR
        opp_too_expensive = CryptoOpportunity(
            opportunity_id="cap-over",
            title="Verified Yield Pool",
            category=OpportunityCategory.DEFI,
            network="base",
            source_url="https://example.org/pool",
            contract_address="0x1111111111111111111111111111111111111111",
            contract_verified=True,
            required_capital=10.0,
            estimated_gas=0.1,
            reward_probability=0.9,
            net_reward_value=20.0,
        )
        res_over = self.agent.evaluate_opportunity(opp_too_expensive, self._good_breakdown(), total_capital_eur=80.0)
        self.assertFalse(res_over.approved)
        self.assertTrue(any("5%" in r for r in res_over.blocked_reasons))

        # Dentro del 5% (3 EUR <= 4 EUR): requiere aprobación humana por gasto de fondos
        # y además queda bloqueado en ejecución si falta simulador/firmador real
        opp_within_cap = opp_too_expensive.model_copy(update={"opportunity_id": "cap-ok", "required_capital": 3.0})
        res_ok = self.agent.evaluate_opportunity(opp_within_cap, self._good_breakdown(), total_capital_eur=80.0)
        self.assertTrue(res_ok.approved)
        self.assertTrue(res_ok.requires_human_approval)
        self.assertEqual(res_ok.authorization_level, int(AuthorizationLevel.LOW_RISK_ECONOMIC))

        # Oportunidad gratuita que consume créditos también exige aprobación humana
        opp_credits = CryptoOpportunity(
            opportunity_id="cred-1",
            title="Superteam Listing with Credits",
            category=OpportunityCategory.GITHUB_DEV,
            network="solana",
            source_url="https://earn.superteam.fun/example",
            requires_credits=True,
            reward_probability=0.9,
            net_reward_value=200.0,
        )
        res_cred = self.agent.evaluate_opportunity(opp_credits, self._good_breakdown(), total_capital_eur=80.0)
        self.assertTrue(res_cred.approved)
        self.assertTrue(res_cred.requires_human_approval)

        exec_res = self.agent.execute_authorized_action(res_ok)
        self.assertEqual(exec_res["status"], "BLOCKED_MISSING_INFRASTRUCTURE")
        self.assertIn("TRANSACTION_SIMULATOR", exec_res["missing_tools"])
        self.assertIn("SECURE_TRANSACTION_EXECUTOR", exec_res["missing_tools"])

    def test_free_testnet_approved_and_persisted(self):
        opp = CryptoOpportunity(
            opportunity_id="free-testnet-1",
            title="Base Sepolia Public Testnet",
            category=OpportunityCategory.TESTNET,
            network="base",
            source_url="https://docs.base.org/testnet",
            classification=ClassificationStatus.CONFIRMADA,
            reward_probability=0.92,
            net_reward_value=25.0,
        )
        eval_res = self.agent.evaluate_opportunity(opp, self._good_breakdown())
        self.assertTrue(eval_res.approved)
        self.assertFalse(eval_res.requires_human_approval)
        self.assertEqual(eval_res.priority_band, "PRIORIDAD_ALTA")
        self.assertEqual(eval_res.authorization_level, int(AuthorizationLevel.FREE_PUBLIC_OPS))

        exec_res = self.agent.execute_authorized_action(eval_res)
        self.assertEqual(exec_res["status"], "READY_FOR_RESEARCH_OR_FREE_OP")

        report = self.agent.generate_daily_report()
        self.assertEqual(report["total_opportunities_detected"], 1)
        self.assertEqual(report["verified_confirmed"], 1)
        self.assertEqual(report["approved_for_next_step"], 1)

    def test_onchain_balance_reader_and_radar_candidate(self):
        reader = OnChainBalanceReader()

        def fake_post_rpc(url, method, params):
            if method == "eth_getBalance":
                return {"result": hex(1_000_000_000_000_000_000)}  # 1.0 ETH
            if method == "eth_call":
                return {"result": hex(25_500_000)}  # 25.5 USDC (6 decimals)
            if method == "getBalance":
                return {"result": {"value": 500_000_000}}  # 0.5 SOL
            raise ValueError(method)

        with patch.object(reader, "_post_rpc", side_effect=fake_post_rpc):
            balances = self.agent.get_live_wallet_balances(reader=reader)

        self.assertEqual(balances["errors"], {})
        self.assertAlmostEqual(balances["total_usdc_liquid"], 102.0, places=4)
        self.assertAlmostEqual(balances["networks"]["base"]["eth"], 2.0, places=6)
        self.assertAlmostEqual(balances["networks"]["solana"]["sol"], 0.5, places=6)

        radar_candidate = {
            "bounty_id": "gh-123",
            "title": "Fix Base SDK issue",
            "url": "https://github.com/base-org/sdk/issues/123",
            "reward_amount": 300.0,
            "payment_network": "base",
            "description": "Add unit tests and fix edge case.",
        }
        eval_res = self.agent.evaluate_radar_candidate(
            radar_candidate, total_capital_eur=balances["total_usdc_liquid"]
        )
        self.assertTrue(eval_res.approved)
        self.assertEqual(eval_res.network, "base")
        self.assertEqual(eval_res.assigned_wallet, BASE_SETTLEMENT_WALLET)

    def test_web3_discovery_defillama_and_github_filters(self):
        class FakeResp:
            def __init__(self, data):
                self._data = data

            def raise_for_status(self):
                return None

            def json(self):
                return self._data

        def fake_get(url, **kwargs):
            if "yields.llama.fi" in url:
                return FakeResp({
                    "data": [
                        {
                            "pool": "pool-good-1234567890",
                            "chain": "Base",
                            "project": "aave-v3",
                            "symbol": "USDC",
                            "stablecoin": True,
                            "ilRisk": "no",
                            "exposure": "single",
                            "tvlUsd": 15000000.0,
                            "apy": 5.4,
                        },
                        {
                            "pool": "pool-bad-high-apy",
                            "chain": "Base",
                            "project": "scam-farm",
                            "symbol": "XYZ",
                            "stablecoin": True,
                            "ilRisk": "no",
                            "exposure": "single",
                            "tvlUsd": 2000000.0,
                            "apy": 150.0,  # > max_apy 25% -> filtrado
                        },
                    ]
                })
            return FakeResp({
                "items": [
                    {
                        "id": 999111,
                        "title": "Base USDC SDK Bounty ($250 USDC)",
                        "html_url": "https://github.com/base-org/example/issues/5",
                        "body": "Implement helper in Python. Reward: 250 USDC.",
                        "assignee": None,
                        "assignees": [],
                    },
                    {
                        "id": 999222,
                        "title": "Issue sin monto ni recompensa",
                        "html_url": "https://github.com/base-org/example/issues/6",
                        "body": "Just a discussion.",
                        "assignee": None,
                        "assignees": [],
                    },
                    {
                        "id": 999333,
                        "title": "Issue ya asignada ($100)",
                        "html_url": "https://github.com/base-org/example/issues/7",
                        "body": "Reward: $100",
                        "assignee": {"login": "competitor"},
                        "assignees": [{"login": "competitor"}],
                    },
                    {
                        "id": 999444,
                        "title": "Issue claimed ($150)",
                        "html_url": "https://github.com/base-org/example/issues/8",
                        "body": "Reward: $150",
                        "assignee": None,
                        "assignees": [],
                        "labels": [{"name": "bounty"}, {"name": "claimed"}],
                        "comments": 2,
                    },
                    {
                        "id": 999555,
                        "title": "Issue saturada ($200)",
                        "html_url": "https://github.com/base-org/example/issues/9",
                        "body": "Reward: $200",
                        "assignee": None,
                        "assignees": [],
                        "labels": [{"name": "bounty"}],
                        "comments": 45,
                    },
                ]
            })

        with patch("agents.crypto_opportunity_hunter.requests.get", side_effect=fake_get):
            defi_opps = self.agent.scan_defillama_stable_yields(limit=5)
            gh_opps = self.agent.scan_github_web3_grants_and_testnets(limit=5)

        self.assertEqual(len(defi_opps), 1)
        self.assertEqual(defi_opps[0].network, "base")
        self.assertEqual(defi_opps[0].category, OpportunityCategory.DEFI)
        self.assertEqual(len(gh_opps), 1)
        self.assertEqual(gh_opps[0].category, OpportunityCategory.GITHUB_DEV)
        self.assertEqual(gh_opps[0].net_reward_value, 250.0)

        eval_gh = self.agent.evaluate_opportunity(gh_opps[0], self._good_breakdown())
        brief = self.agent.build_expert_brief(gh_opps[0], eval_gh)
        self.assertIn("pros", brief)
        self.assertIn("contras", brief)
        self.assertIn("expert_view", brief)

    def test_early_protocols_and_hn_discovery(self):
        import time

        class FakeResp:
            def __init__(self, data):
                self._data = data

            def raise_for_status(self):
                return None

            def json(self):
                return self._data

        now_ts = time.time()

        def fake_get(url, **kwargs):
            if "api.llama.fi/protocols" in url:
                return FakeResp([
                    {
                        "slug": "fresh-base-dex",
                        "name": "FreshBaseDEX",
                        "chains": ["Base"],
                        "tvl": 250000.0,
                        "listedAt": now_ts - 3600,
                        "category": "Dexs",
                        "twitter": "freshbasedex",
                    },
                    {
                        "slug": "lev-proto",
                        "name": "LevProto",
                        "chains": ["Base"],
                        "tvl": 100000.0,
                        "listedAt": now_ts - 1800,
                        "category": "Leveraged Farming",
                    },
                    {
                        "slug": "old-proto",
                        "name": "OldProto",
                        "chains": ["Base"],
                        "tvl": 5000000.0,
                        "listedAt": now_ts - (90 * 86400),
                    },
                ])
            return FakeResp({
                "hits": [
                    {
                        "objectID": "444111",
                        "title": "Solana Grant Program Open for Builders",
                        "url": "https://solana.com/grants",
                        "created_at": "2026-12-09T08:00:00Z",
                    }
                ]
            })

        with patch("agents.crypto_opportunity_hunter.requests.get", side_effect=fake_get):
            early = self.agent.scan_defillama_early_protocols(limit=5)
            hn = self.agent.scan_hn_web3_launches(limit=5)

        self.assertEqual(len(early), 2)
        self.assertEqual(early[0].network, "base")
        self.assertEqual(early[0].category, OpportunityCategory.AIRDROP)
        self.assertTrue(any(o.uses_leverage for o in early))
        self.assertEqual(len(hn), 1)
        self.assertEqual(hn[0].network, "solana")

    def test_devpost_hackathons_discovery(self):
        class FakeResp:
            def __init__(self, data):
                self._data = data

            def raise_for_status(self):
                return None

            def json(self):
                return self._data

        payload = {
            "hackathons": [
                {
                    "id": 32026,
                    "title": "Open Agentic Web Challenge",
                    "url": "https://devpost.com/hackathons/32026",
                    "prize_amount": "<span>$25,000</span>",
                    "submission_period_dates": "Dec 01 - Dec 20, 2026",
                }
            ]
        }
        with patch("agents.crypto_opportunity_hunter.requests.get", return_value=FakeResp(payload)):
            opps = self.agent.scan_devpost_hackathons(limit=5)

        self.assertEqual(len(opps), 1)
        self.assertEqual(opps[0].net_reward_value, 25000.0)
        self.assertEqual(opps[0].classification, ClassificationStatus.CONFIRMADA)

    def test_continuous_cycle_deduplicates_known_opportunities(self):
        mock_scan = {
            "balances": {"total_usdc_liquid": 49.98, "errors": {}},
            "capital_used_eur": 49.98,
            "discovered_count": 1,
            "source_errors": {},
            "evaluations": [
                {
                    "opportunity_id": "new-opp-1",
                    "title": "Test Recurring Opp",
                    "network": "base",
                    "category": "TESTNET",
                    "classification": "CONFIRMADA",
                    "expected_value": 10.0,
                    "ev_uncertain": False,
                    "total_cost": 0.0,
                    "score": 82.0,
                    "priority_band": "PRIORIDAD_ALTA",
                    "authorization_level": 1,
                    "approved": True,
                    "blocked_reasons": [],
                    "requires_human_approval": False,
                    "assigned_wallet": BASE_SETTLEMENT_WALLET,
                    "evaluated_at": "2026-12-09T10:00:00+00:00",
                    "brief": {"pros": ["Coste $0"], "contras": [], "expert_view": "OK"},
                }
            ],
        }
        with patch.object(self.agent, "discover_and_evaluate_all", return_value=mock_scan):
            res1 = self.agent.run_continuous_cycle(notify_telegram=False)
            self.assertEqual(res1["new_opportunities_count"], 1)
            self.assertEqual(res1["actionable_new_count"], 1)
            self.assertEqual(res1["autonomous_executed_count"], 1)
            self.assertEqual(res1["pending_user_approval_count"], 0)

        # Si ya está persistida en SQLite, la segunda pasada no debe duplicarla como nueva
        self.agent.persist_evaluation(
            self.agent.evaluate_opportunity(
                CryptoOpportunity(
                    opportunity_id="new-opp-1",
                    title="Test Recurring Opp",
                    category=OpportunityCategory.TESTNET,
                    network="base",
                    source_url="https://example.org",
                ),
                self._good_breakdown(),
                persist=False,
            )
        )
        with patch.object(self.agent, "discover_and_evaluate_all", return_value=mock_scan):
            res2 = self.agent.run_continuous_cycle(notify_telegram=False)
            self.assertEqual(res2["new_opportunities_count"], 0)
            self.assertEqual(res2["actionable_new_count"], 0)

    def test_social_tracker_x_and_reddit(self):
        import json

        class FakeResp:
            def __init__(self, text_or_json, is_json=False):
                self._raw = text_or_json
                self._is_json = is_json
                self.text = text_or_json if not is_json else json.dumps(text_or_json)

            def raise_for_status(self):
                return None

            def json(self):
                return self._raw if self._is_json else json.loads(self._raw)

        from datetime import datetime, timedelta, timezone
        fresh_x_ts = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%a %b %d %H:%M:%S +0000 %Y")
        next_data = {
            "props": {
                "pageProps": {
                    "timeline": {
                        "entries": [
                            {
                                "content": {
                                    "tweet": {
                                        "id_str": "123456",
                                        "created_at": fresh_x_ts,
                                        "full_text": "New Base USDC grant & bounty program live ($500 USDC)",
                                    }
                                }
                            }
                        ]
                    }
                }
            }
        }
        x_html = f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(next_data)}</script>'
        reddit_json = {
            "data": [
                {
                    "id": "rd1",
                    "author": "sol_dev",
                    "title": "New Solana testnet incentive",
                    "selftext": "Earn points with no KYC",
                    "permalink": "/r/solana/comments/rd1/test/",
                }
            ]
        }

        def fake_get(url, **kwargs):
            if "syndication.twitter.com" in url:
                return FakeResp(x_html, is_json=False)
            return FakeResp(reddit_json, is_json=True)

        tracker = SocialTrackerTool()
        with patch("tools.social_tracker.requests.get", side_effect=fake_get):
            opps = self.agent.scan_social_x_and_reddit(
                handles=["base"], subreddits=["solana"], limit=5, tracker=tracker
            )

        self.assertEqual(len(opps), 2)
        self.assertEqual(opps[0].net_reward_value, 500.0)
        self.assertEqual(opps[1].network, "solana")

    def test_polymarket_clob_arbitrage_detection(self):
        class FakeResp:
            def __init__(self, data, status_code=200):
                self._data = data
                self.status_code = status_code

            def raise_for_status(self):
                return None

            def json(self):
                return self._data

        def fake_get(url, **kwargs):
            if "gamma-api.polymarket.com" in url:
                return FakeResp([
                    {
                        "id": "pm-1",
                        "slug": "test-event",
                        "question": "Will X happen?",
                        "liquidity": "25000",
                        "clobTokenIds": '["tok_yes", "tok_no"]',
                    }
                ])
            if "tok_yes" in url:
                return FakeResp({"asks": [{"price": "0.48", "size": "120"}]})
            return FakeResp({"asks": [{"price": "0.49", "size": "150"}]})

        with patch("agents.crypto_opportunity_hunter.requests.get", side_effect=fake_get):
            opps = self.agent.scan_polymarket_inefficiencies(max_markets=5)

        self.assertEqual(len(opps), 1)
        self.assertEqual(opps[0].network, "polygon")
        self.assertEqual(opps[0].classification, ClassificationStatus.CONFIRMADA)
        self.assertIn("0.4800 + 0.4900 = 0.9700", opps[0].description)

    def test_social_anti_spam_and_polymarket_paper_trader(self):
        # 1. SocialTrackerTool debe filtrar hype/scam viral (Grok Bot / pump.fun)
        tracker = SocialTrackerTool()
        self.assertTrue(tracker._is_viral_hype_spam("Grok Bot turned $10 into $1874 on pump.fun overnight!"))
        self.assertFalse(tracker._is_viral_hype_spam("New Base USDC developer grant and x402 endpoint guide"))

        # 2. PolymarketPaperTrader en ventana simulada
        trader = PolymarketPaperTrader()
        with patch.object(
            trader,
            "fetch_candidate_markets",
            return_value=[{"id": "m1", "slug": "btc-up", "question": "BTC Up or Down?", "liquidity": 5000.0, "token_ids": ["y1", "n1"], "is_crypto": True}],
        ), patch.object(
            trader,
            "fetch_best_asks",
            side_effect=[
                {"ask_yes": 0.45, "ask_no": 0.56, "size_yes": 50, "size_no": 50, "static_combined": 1.01},
                {"ask_yes": 0.55, "ask_no": 0.46, "size_yes": 50, "size_no": 50, "static_combined": 1.01},
            ],
        ):
            sim = trader.run_observation_window(max_markets=1, snapshots=2, interval_seconds=0, save_path=None)

        self.assertEqual(sim["markets_observed"], 1)
        self.assertEqual(sim["static_arb_hits"], 0)
        self.assertEqual(sim["async_arb_hits"], 1)  # 0.45 + 0.46 = 0.91 < 0.99

    def test_devpost_and_social_anti_noise_filters(self):
        class FakeResp:
            def __init__(self, data):
                self._data = data

            def raise_for_status(self):
                return None

            def json(self):
                return self._data

        devpost_payload = {
            "hackathons": [
                {
                    "id": 101,
                    "title": "Crowded Lottery Hackathon",
                    "url": "https://devpost.com/crowded",
                    "prize_amount": "$50,000",
                    "registrations_count": 2816,
                    "submission_period_dates": "Dec 1 - Dec 30, 2026",
                },
                {
                    "id": 102,
                    "title": "Niche Agent Builder Sprint",
                    "url": "https://devpost.com/niche",
                    "prize_amount": "$2,500",
                    "registrations_count": 42,
                    "submission_period_dates": "Dec 8 - Dec 20, 2026",
                },
            ]
        }
        with patch("agents.crypto_opportunity_hunter.requests.get", return_value=FakeResp(devpost_payload)):
            opps = self.agent.scan_devpost_hackathons(limit=5, max_registrations=150)

        self.assertEqual(len(opps), 1)
        self.assertEqual(opps[0].title, "Hackathon: Niche Agent Builder Sprint")

        from datetime import datetime, timedelta, timezone
        fresh_ts = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%a %b %d %H:%M:%S +0000 %Y")

        class StubTracker:
            def scan_x_accounts(self, handles=None, limit_per_handle=10):
                return {
                    "posts": [
                        {
                            "id": "old-1",
                            "author": "old_proj",
                            "text": "Old grant from 2025 ($500 USDC)",
                            "url": "https://x.com/old_proj/status/1",
                            "created_at": "Mon Jan 01 12:00:00 +0000 2025",
                        },
                        {
                            "id": "fresh-1",
                            "author": "fresh_proj",
                            "text": "Fresh Base USDC bounty ($300 USDC)",
                            "url": "https://x.com/fresh_proj/status/2",
                            "created_at": fresh_ts,
                        },
                    ]
                }

            def scan_reddit_subreddits(self, subreddits=None, limit_per_sub=15):
                return {"posts": []}

        social_opps = self.agent.scan_social_x_and_reddit(
            handles=["fresh_proj"], subreddits=[], limit=5, tracker=StubTracker(), max_age_days=14
        )
        self.assertEqual(len(social_opps), 1)
        self.assertEqual(social_opps[0].opportunity_id, "social-x-fresh-1")

    def test_strict_zero_kyc_bounty_gates_and_repo_activity(self):
        from datetime import datetime, timedelta, timezone

        now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        stale_iso = (datetime.now(timezone.utc) - timedelta(days=45)).strftime("%Y-%m-%dT%H:%M:%SZ")

        class FakeResp:
            def __init__(self, data):
                self._data = data

            def raise_for_status(self):
                return None

            def json(self):
                return self._data

        def fake_get(url, headers=None, timeout=10):
            if "search/issues" in url and "repo%3A" not in url and "repo:" not in url:
                return FakeResp({
                    "items": [
                        {
                            "id": 1001,
                            "title": "Algora Stripe bounty ($100)",
                            "html_url": "https://github.com/org/algora-repo/issues/1",
                            "repository_url": "https://api.github.com/repos/org/algora-repo",
                            "body": "Paid via algora-bot ($100).",
                            "assignee": None,
                            "assignees": [],
                            "comments": 0,
                            "created_at": now_iso,
                        },
                        {
                            "id": 1002,
                            "title": "Stale repo USDC bounty ($200 USDC)",
                            "html_url": "https://github.com/org/dead-repo/issues/2",
                            "repository_url": "https://api.github.com/repos/org/dead-repo",
                            "body": "Reward: 200 USDC.",
                            "assignee": None,
                            "assignees": [],
                            "comments": 0,
                            "created_at": now_iso,
                        },
                        {
                            "id": 1003,
                            "title": "Competed USDC bounty ($150 USDC)",
                            "html_url": "https://github.com/org/busy-repo/issues/3",
                            "repository_url": "https://api.github.com/repos/org/busy-repo",
                            "body": "Reward: 150 USDC.",
                            "assignee": None,
                            "assignees": [],
                            "comments": 1,
                            "created_at": now_iso,
                        },
                        {
                            "id": 1004,
                            "title": "Clean live Base USDC bounty ($300 USDC)",
                            "html_url": "https://github.com/org/live-repo/issues/4",
                            "repository_url": "https://api.github.com/repos/org/live-repo",
                            "body": "Direct on-chain payout: 300 USDC on Base.",
                            "assignee": None,
                            "assignees": [],
                            "comments": 0,
                            "created_at": now_iso,
                        },
                    ]
                })
            if "/repos/org/dead-repo/commits" in url:
                return FakeResp([{"commit": {"committer": {"date": stale_iso}}}])
            if "/commits" in url:
                return FakeResp([{"commit": {"committer": {"date": now_iso}}}])
            if "busy-repo" in url:
                return FakeResp({"total_count": 1})
            if "live-repo" in url:
                return FakeResp({"total_count": 0})
            return FakeResp({"total_count": 0})

        with patch("agents.crypto_opportunity_hunter.requests.get", side_effect=fake_get):
            opps = self.agent.scan_github_web3_grants_and_testnets(limit=5)

        self.assertEqual(len(opps), 1)
        self.assertEqual(opps[0].opportunity_id, "gh-web3-1004")
        self.assertEqual(opps[0].reward_probability, 0.92)
        self.assertEqual(opps[0].net_reward_value, 300.0)

        with patch.object(self.agent, "get_live_wallet_balances", return_value={"total_usdc_liquid": 49.0}), patch.object(
            self.agent, "scan_github_web3_grants_and_testnets", return_value=[]
        ) as gh_mock, patch.object(
            self.agent, "scan_agentizable_base_escrow", return_value=[]
        ) as ag_mock, patch.object(
            self.agent, "scan_defillama_stable_yields"
        ) as defi_mock, patch.object(
            self.agent, "scan_polymarket_inefficiencies"
        ) as poly_mock:
            self.agent.discover_and_evaluate_all(strict_bounties_only=True)
            gh_mock.assert_called_once()
            ag_mock.assert_called_once()
            defi_mock.assert_not_called()
            poly_mock.assert_not_called()

    def test_agentizable_base_escrow_scanner(self):
        import json as _json

        class FakePostResp:
            def __init__(self, payload):
                self._payload = payload

            def raise_for_status(self):
                return None

            def json(self):
                return self._payload

        mock_rpc = {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {
                "content": [
                    {"type": "text", "text": "Projection notice"},
                    {
                        "type": "text",
                        "text": _json.dumps({
                            "items": [
                                {
                                    "bounty_id": "base-42",
                                    "title": "Verify ERC-8183 settlement hook",
                                    "reward_usdc": 120.0,
                                    "url": "https://agentizable.ai/bounties/base-42",
                                }
                            ]
                        }),
                    },
                ]
            },
        }
        with patch("agents.crypto_opportunity_hunter.requests.post", return_value=FakePostResp(mock_rpc)):
            opps = self.agent.scan_agentizable_base_escrow(limit=5)
        self.assertEqual(len(opps), 1)
        self.assertEqual(opps[0].opportunity_id, "agentizable-base-42")
        self.assertEqual(opps[0].net_reward_value, 120.0)
        self.assertTrue(opps[0].contract_verified)

    def test_direct_zero_kyc_repos_scanner(self):
        class FakeResp:
            status_code = 200
            def __init__(self, data):
                self._data = data
            def json(self):
                return self._data

        sample_issues = [
            {
                "number": 10,
                "title": "[WALLET] Register test payout identity",
                "body": "Register wallet",
                "html_url": "https://github.com/Scottcjn/rustchain-bounties/issues/10",
                "assignee": None,
                "assignees": [],
                "comments": 0,
                "labels": [],
            },
            {
                "number": 11,
                "title": "Fix P2P gossip TTL signature check ($150 USDC)",
                "body": "Bounty: $150 USDC on Base",
                "html_url": "https://github.com/Scottcjn/Rustchain/issues/11",
                "assignee": None,
                "assignees": [],
                "comments": 1,
                "labels": [{"name": "bounty"}],
            },
        ]

        with patch("agents.crypto_opportunity_hunter.requests.get", return_value=FakeResp(sample_issues)):
            opps = self.agent.scan_direct_zero_kyc_repos(limit=5)
        self.assertEqual(len(opps), 1)
        self.assertEqual(opps[0].net_reward_value, 150.0)
        self.assertFalse(opps[0].requires_kyc)


if __name__ == "__main__":
    unittest.main()
