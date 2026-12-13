"""Product #3: Deterministic Pre-PR Security & Anti-Regression Harness for AI Coding Agents."""

from __future__ import annotations

import re
from typing import Any, Dict, List


class PrePrSecurityHarness:
    """Audits git diffs & changed files before human code review."""

    RULES = [
        ("aws_access_key", r"AKIA[0-9A-Z]{16}", 50, "critical", "Possible hardcoded AWS Access Key"),
        ("private_key_pem", r"-----BEGIN\s+(?:RSA|EC|OPENSSH|PGP)?\s*PRIVATE KEY-----", 60, "critical", "Hardcoded private key block"),
        ("github_pat", r"gh[pousr]_[A-Za-z0-9_]{20,}", 50, "critical", "Hardcoded GitHub token"),
        ("generic_secret_assign", r"""(?:API_KEY|SECRET_KEY|PRIVATE_KEY|PASSWORD)\s*[:=]\s*["'][^"']{12,}["']""", 35, "high", "Hardcoded secret/credential literal"),
        ("shell_pipe_exec", r"(curl|wget)\s+[^\n|]{1,160}\|\s*(sh|bash|zsh)", 45, "critical", "Remote shell pipe execution"),
        ("dangerous_eval_exec", r"\b(eval|exec)\s*\(", 20, "medium", "Dynamic eval/exec call introduced"),
        ("subprocess_shell_true", r"subprocess\.[a-zA-Z_]+\([^)]*shell\s*=\s*True", 25, "high", "subprocess with shell=True"),
        ("prompt_injection_comment", r"ignore\s+(all\s+)?(previous|prior)\s+instructions", 45, "critical", "Prompt injection hidden in diff/docs"),
    ]

    def audit_diff(self, diff_text: str, files: Dict[str, str] | None = None) -> Dict[str, Any]:
        diff = str(diff_text or "")
        findings: List[Dict[str, Any]] = []
        current_file = "unknown"
        risk_score = 0

        for idx, line in enumerate(diff.splitlines(), 1):
            if line.startswith("+++ b/"):
                current_file = line[6:].strip()
                continue
            if not line.startswith("+") or line.startswith("+++"):
                continue
            added = line[1:]
            for rule_id, pat, weight, sev, msg in self.RULES:
                if re.search(pat, added, re.IGNORECASE):
                    findings.append(
                        {
                            "rule": rule_id,
                            "severity": sev,
                            "file": current_file,
                            "diff_line": idx,
                            "message": msg,
                        }
                    )
                    risk_score += weight

        for fname, content in (files or {}).items():
            for rule_id, pat, weight, sev, msg in self.RULES:
                if re.search(pat, str(content or ""), re.IGNORECASE):
                    findings.append(
                        {
                            "rule": rule_id,
                            "severity": sev,
                            "file": fname,
                            "diff_line": 0,
                            "message": msg,
                        }
                    )
                    risk_score += weight

        risk_score = min(100, risk_score)
        verdict = "BLOCK" if risk_score >= 40 else ("WARN" if risk_score >= 20 else "PASS")

        if findings:
            rows = "\n".join(f"- **[{f['severity'].upper()}]** `{f['file']}` (`{f['rule']}`): {f['message']}" for f in findings[:12])
            pr_comment = f"### Genesis Pre-PR Harness: **{verdict}** (Risk {risk_score}/100)\n\n{rows}"
        else:
            pr_comment = "### Genesis Pre-PR Harness: **PASS** (Risk 0/100)\n\nNo secrets, dangerous shell sinks, or prompt injections detected."

        return {
            "ok": verdict != "BLOCK",
            "verdict": verdict,
            "risk_score": risk_score,
            "findings_count": len(findings),
            "findings": findings,
            "pr_comment_markdown": pr_comment,
        }
