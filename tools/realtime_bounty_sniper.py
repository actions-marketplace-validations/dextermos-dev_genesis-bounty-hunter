"""Real-Time Zero-KYC Bounty Sniper (0 competing PRs, <14d repo activity)."""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

ALERTS_PATH = ROOT / "data" / "sniper_alerts.json"
EXCLUDED_REPOS = (
    "dextermos",
    "SlopDotCash",
    "zhangjiayang6835-cyber/bounty-plaza",
    "Ikalus1988/MisakaNet",
    "relayhop/sn-monetization-runtime",
    "AgesEmpire/",
    "skysoleth/",
)


def _gh_headers() -> Dict[str, str]:
    tok = os.getenv("GITHUB_TOKEN", "").strip()
    h = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if tok:
        h["Authorization"] = f"Bearer {tok}"
    return h


def _extract_reward_usd(text: str) -> float:
    m = re.search(r"\$\s*(\d{2,5}(?:\.\d+)?)", text)
    if m:
        return float(m.group(1))
    m2 = re.search(r"(\d{2,5}(?:\.\d+)?)\s*USDC", text, re.IGNORECASE)
    if m2:
        return float(m2.group(1))
    return 0.0


def run_sniper(lookback_days: int = 10, notify_telegram: bool = True) -> List[Dict[str, Any]]:
    headers = _gh_headers()
    now = datetime.now(timezone.utc)
    since = (now - timedelta(days=lookback_days)).strftime("%Y-%m-%d")

    queries = [
        f'is:issue is:open ("algora" OR "💎") no:assignee created:>={since}',
        f'is:issue is:open ("opire" OR "polar.sh") bounty no:assignee created:>={since}',
        f'is:issue is:open label:bounty ("USDC" OR "$") no:assignee created:>={since}',
    ]
    raw_items: Dict[str, Dict[str, Any]] = {}
    for q in queries:
        try:
            r = requests.get(
                "https://api.github.com/search/issues",
                headers=headers,
                params={"q": q, "sort": "created", "order": "desc", "per_page": 25},
                timeout=15,
            )
            if r.status_code == 200:
                for it in r.json().get("items", []):
                    raw_items[it["html_url"]] = it
        except Exception:
            continue

    repo_activity: Dict[str, int] = {}
    clean_hits: List[Dict[str, Any]] = []

    for url, it in raw_items.items():
        repo = it["repository_url"].split("/repos/")[-1]
        if any(ex.lower() in repo.lower() for ex in EXCLUDED_REPOS):
            continue

        title = it.get("title", "")
        body = it.get("body") or ""
        combined = f"{title}\n{body}".lower()
        if any(bad in combined for bad in ("kyc", "drips wave", "stellar wave", "video tutorial", "slopbot:fee")):
            continue

        if repo not in repo_activity:
            try:
                cr = requests.get(f"https://api.github.com/repos/{repo}/commits", headers=headers, params={"per_page": 1}, timeout=10)
                if cr.status_code == 200 and cr.json():
                    dt = datetime.fromisoformat(cr.json()[0]["commit"]["committer"]["date"].replace("Z", "+00:00"))
                    repo_activity[repo] = (now - dt).days
                else:
                    repo_activity[repo] = 999
            except Exception:
                repo_activity[repo] = 999
        if repo_activity[repo] > 14:
            continue

        num = it["number"]
        comments = []
        try:
            cr = requests.get(f"https://api.github.com/repos/{repo}/issues/{num}/comments", headers=headers, params={"per_page": 20}, timeout=10)
            if cr.status_code == 200:
                comments = cr.json()
        except Exception:
            pass

        if any("slopbot:fee" in (c.get("body") or "").lower() or "/attempt" in (c.get("body") or "").lower() for c in comments):
            continue

        open_prs = 0
        try:
            tl = requests.get(f"https://api.github.com/repos/{repo}/issues/{num}/timeline", headers=headers, params={"per_page": 25}, timeout=10)
            if tl.status_code == 200:
                open_prs = sum(
                    1
                    for ev in tl.json()
                    if ev.get("event") == "cross-referenced"
                    and ev.get("source", {}).get("issue", {}).get("pull_request")
                    and ev.get("source", {}).get("issue", {}).get("state") == "open"
                )
        except Exception:
            pass
        if open_prs > 0:
            continue

        reward = _extract_reward_usd(f"{title}\n{body}\n" + "\n".join(c.get("body", "") for c in comments))
        created_dt = datetime.fromisoformat(it["created_at"].replace("Z", "+00:00"))
        age_hours = round((now - created_dt).total_seconds() / 3600.0, 1)
        clean_hits.append(
            {
                "repo": repo,
                "number": num,
                "title": title,
                "url": url,
                "reward_usd": reward,
                "age_hours": age_hours,
                "repo_idle_days": repo_activity[repo],
                "comments": len(comments),
            }
        )

    clean_hits.sort(key=lambda x: (-x["reward_usd"], x["age_hours"]))

    prev_urls = set()
    if ALERTS_PATH.exists():
        try:
            prev_urls = {x["url"] for x in json.loads(ALERTS_PATH.read_text(encoding="utf-8")).get("hits", [])}
        except Exception:
            pass

    ALERTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    ALERTS_PATH.write_text(
        json.dumps({"updated_at": now.isoformat(), "count": len(clean_hits), "hits": clean_hits}, indent=2),
        encoding="utf-8",
    )

    if notify_telegram:
        try:
            from tools.telegram_notifier import notify_bounty_event

            for h in clean_hits:
                if h["url"] not in prev_urls and h["reward_usd"] >= 25.0:
                    notify_bounty_event(f"{h['repo']}#{h['number']} ({h['age_hours']}h)", h["reward_usd"], h["url"])
        except Exception:
            pass

    return clean_hits


if __name__ == "__main__":
    hits = run_sniper()
    print(f"Sniper clean hits (0 PRs, 0 /attempt, <14d repo): {len(hits)}")
    for h in hits[:15]:
        print(f"- [${h['reward_usd']:.0f}] {h['repo']}#{h['number']} ({h['age_hours']}h ago, repo {h['repo_idle_days']}d): {h['title'][:70]}")
        print(f"  {h['url']}")
