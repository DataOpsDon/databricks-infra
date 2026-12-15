#!/usr/bin/env python3
"""Create / update / close GitHub issues from a threat-model gate result.

Runs ONLY in the trusted `file-issues` job (push to main). It reads gate.json as
DATA: every field is validated and sanitised before it reaches an issue title or
body. Needs the `gh` CLI with GH_TOKEN (issues: write). Standard library only.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys

LABEL = "threat-model"
SEV_LABEL = {"Critical": "severity:critical", "Important": "severity:important",
             "Moderate": "severity:moderate", "Low": "severity:low"}
ID_RE = re.compile(r"^FIND-\d{2,3}$")


def h(s):
    return hashlib.sha1(s.encode("utf-8")).hexdigest()[:12]


def clean(s, limit=200):
    """Neutralise mentions, HTML and control characters from model-generated text."""
    s = re.sub(r"[\x00-\x1f\x7f]", " ", str(s))
    s = s.replace("@", "@​").replace("<", "&lt;").replace(">", "&gt;")
    return s[:limit]


def gh(*a, check=True, stdin=None):
    r = subprocess.run(["gh", *a], capture_output=True, text=True, input=stdin)
    if check and r.returncode != 0:
        print(f"gh {' '.join(a[:3])} failed: {r.stderr.strip()}", file=sys.stderr)
        sys.exit(1)
    return r.stdout


sys.stdout.reconfigure(encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gate", required=True)
    ap.add_argument("--run-url", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    g = json.load(open(args.gate, encoding="utf-8"))
    if not isinstance(g.get("new_findings"), list) or not isinstance(g.get("current_keys"), list):
        sys.exit("gate.json malformed")
    if g.get("errors"):
        sys.exit("gate.json reports errors; not touching issues")

    waived = {f["key"] for f in g.get("waived", [])}
    for lab, color in [(LABEL, "5319e7")] + [(v, "d93f0b") for v in SEV_LABEL.values()]:
        if not args.dry_run:
            gh("label", "create", lab, "--color", color, "--force", check=False)

    existing = json.loads(gh("issue", "list", "--label", LABEL, "--state", "all",
                             "--limit", "500", "--json", "number,state,body"))
    by_key = {}
    for i in existing:
        m = re.search(r"<!-- tm-key:([0-9a-f]{12}) tm-loose:([0-9a-f]{12}) -->", i.get("body") or "")
        if m:
            by_key[m.group(1)] = (i, m.group(2))

    # 1) file new findings
    for f in g["new_findings"]:
        if f["key"] in waived or not ID_RE.match(str(f.get("id", ""))) or f.get("severity") not in SEV_LABEL:
            continue
        kh, lh = h(f["key"]), h(f["loose_key"])
        if kh in by_key:
            continue
        files = ", ".join(f"`{clean(x, 120)}`" for x in f.get("evidence_files", [])[:8])
        body = (f"<!-- tm-key:{kh} tm-loose:{lh} -->\n"
                f"**Severity:** {f['severity']}  |  **Tier:** T{int(f['tier'])}  |  "
                f"**CWE:** {clean(f.get('cwe') or 'n/a', 20)}  |  **Effort:** {clean(f.get('effort') or 'n/a', 20)}\n\n"
                f"**Component:** {clean(f.get('component') or 'n/a', 80)}\n\n"
                f"**Evidence:** {files or 'see report'}\n\n"
                f"Raised automatically by the threat-model workflow ({clean(args.run_url, 300)}). "
                f"Full detail is in the `threat-model-report` artifact of that run, under `3-findings.md`. "
                f"This issue closes itself when a later analysis no longer reports the finding. "
                f"To accept the risk instead, add an expiring entry to `threat-model/waivers.json`.\n")
        title = f"[Threat model] {clean(f['id'], 10)}: {clean(f['title'])}"
        print(f"create: {title}")
        if not args.dry_run:
            gh("issue", "create", "--title", title, "--body-file", "-",
               "--label", LABEL, "--label", SEV_LABEL[f["severity"]], stdin=body)

    # 2) close issues whose finding is no longer reported (exact OR loose key absent)
    cur_exact = {h(k) for k in g["current_keys"]}
    cur_loose = {h(k) for k in g.get("current_loose_keys", [])}
    for kh, (issue, lh) in by_key.items():
        if issue["state"] == "OPEN" and kh not in cur_exact and lh not in cur_loose:
            print(f"close: #{issue['number']} (finding no longer reported)")
            if not args.dry_run:
                gh("issue", "close", str(issue["number"]), "--comment",
                   f"Closing: a later threat-model analysis ({clean(args.run_url, 300)}) no longer reports this finding.")


if __name__ == "__main__":
    main()
