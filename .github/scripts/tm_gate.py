#!/usr/bin/env python3
"""Threat-model PR gate.

Compares a freshly generated threat-inventory.json with the committed baseline
and decides pass/fail from FACTS (identity keys, severities, tiers), never from
the report prose. Standard library only.

Exit codes: 0 = pass (or --no-fail), 1 = gate failed, 2 = invalid input.

Outputs (in --out-dir):
  gate.json  machine-readable result (consumed by tm_issues.py)
  gate.md    PR comment body
"""
import argparse
import datetime
import json
import sys
from pathlib import Path

SEVERITY_ORDER = {"Low": 1, "Moderate": 2, "Important": 3, "Critical": 4}
MARKER = "<!-- threat-model-gate -->"


def die(msg):
    print(f"::error::{msg}")
    sys.exit(2)


def load(path, what):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        die(f"cannot read {what} ({path}): {exc}")


def validate(inv, what):
    """Structural sanity checks; a malformed inventory must never pass."""
    for key in ("schema_version", "commit", "components", "threats", "findings", "metrics"):
        if key not in inv:
            die(f"{what}: missing top-level field '{key}'")
    m = inv["metrics"]
    for arr, metric in (("components", "total_components"), ("threats", "total_threats"),
                        ("findings", "total_findings")):
        if len(inv[arr]) != m.get(metric):
            die(f"{what}: len({arr})={len(inv[arr])} != metrics.{metric}={m.get(metric)}")
    for f in inv["findings"]:
        for key in ("id", "title", "severity", "tier", "identity_key"):
            if key not in f:
                die(f"{what}: finding {f.get('id', '?')} missing '{key}'")
        if f["severity"] not in SEVERITY_ORDER:
            die(f"{what}: finding {f['id']} has unknown severity {f['severity']!r}")


def fkey(f):
    k = f["identity_key"]
    return (k.get("component_id", ""), k.get("vulnerability", ""), k.get("attack_surface", ""))


def loose_key(f):
    k = f["identity_key"]
    return (k.get("component_id", ""), k.get("vulnerability", ""))


def tkey(t):
    k = t["identity_key"]
    return (k.get("component_id", ""), k.get("data_flow_id", ""),
            k.get("stride_category", ""), k.get("attack_surface", ""))


def key_str(k):
    return "|".join(k)


def load_waivers(path):
    """waivers.json: {"waivers":[{"key":"Comp|CWE-x|surface","owner":"..","reason":"..","expires":"YYYY-MM-DD"}]}"""
    if not path or not Path(path).exists():
        return {}, []
    data = load(path, "waivers file")
    today = datetime.date.today()
    active, problems = {}, []
    for w in data.get("waivers", []):
        missing = [x for x in ("key", "owner", "reason", "expires") if not w.get(x)]
        if missing:
            problems.append(f"waiver {w.get('key', '?')} missing {missing}; ignored")
            continue
        try:
            exp = datetime.date.fromisoformat(w["expires"])
        except ValueError:
            problems.append(f"waiver {w['key']} has invalid expiry; ignored")
            continue
        if exp < today:
            problems.append(f"waiver {w['key']} expired {w['expires']}; no longer applies")
            continue
        active[w["key"]] = w
    return active, problems


sys.stdout.reconfigure(encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", required=True)
    ap.add_argument("--current", required=True)
    ap.add_argument("--head-sha", required=True, help="commit the analysis must describe")
    ap.add_argument("--fail-on", default="Critical,Important",
                    help="comma list of severities that fail the gate when NEW")
    ap.add_argument("--waivers", default="")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--no-fail", action="store_true", help="always exit 0 (used on push to main)")
    args = ap.parse_args()

    base = load(args.baseline, "baseline inventory")
    cur = load(args.current, "current inventory")
    validate(base, "baseline")
    validate(cur, "current")

    errors, notes = [], []

    # The report must describe the commit under test; blocks stale/copied reports.
    c = str(cur["commit"]).strip()
    if not (args.head_sha.startswith(c) or c.startswith(args.head_sha)) or len(c) < 7:
        errors.append(f"report commit '{c}' does not match head '{args.head_sha[:12]}' (stale or copied report)")

    fail_sev = {s.strip() for s in args.fail_on.split(",") if s.strip()}
    unknown = fail_sev - set(SEVERITY_ORDER)
    if unknown:
        die(f"--fail-on has unknown severities: {sorted(unknown)}")

    waivers, wproblems = load_waivers(args.waivers)
    notes.extend(wproblems)

    base_exact = {fkey(f): f for f in base["findings"]}
    base_loose = {}
    for f in base["findings"]:
        base_loose.setdefault(loose_key(f), f)
    cur_keys = {fkey(f) for f in cur["findings"]}

    new, escalated, waived, loosely = [], [], [], []
    for f in cur["findings"]:
        k = fkey(f)
        prior = base_exact.get(k)
        if prior is None:
            # LLM runs can reword attack_surface; same component+CWE counts as existing.
            prior = base_loose.get(loose_key(f))
            if prior is not None:
                loosely.append(f"{f['id']} matched baseline {prior['id']} on component+CWE only")
        if prior is None:
            new.append(f)
        elif SEVERITY_ORDER[f["severity"]] > SEVERITY_ORDER[prior["severity"]]:
            escalated.append((f, prior))

    resolved = [f for f in base["findings"] if fkey(f) not in cur_keys
                and loose_key(f) not in {loose_key(x) for x in cur["findings"]}]

    base_t = {tkey(t) for t in base["threats"]}
    new_t1 = [t for t in cur["threats"] if t.get("tier") == 1 and tkey(t) not in base_t]

    blocking = []
    for f in new:
        if f["severity"] in fail_sev:
            (waived if key_str(fkey(f)) in waivers else blocking).append(f)
    for f, prior in escalated:
        if f["severity"] in fail_sev:
            (waived if key_str(fkey(f)) in waivers else blocking).append(f)
    blocking_t1 = [t for t in new_t1 if key_str(tkey(t)) not in waivers]

    passed = not (blocking or blocking_t1 or errors)

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    result = {
        "pass": passed,
        "head_sha": args.head_sha,
        "baseline_commit": base["commit"],
        "current_commit": cur["commit"],
        "fail_on": sorted(fail_sev),
        "errors": errors,
        "notes": notes + loosely,
        "blocking_findings": [slim(f) for f in blocking],
        "blocking_tier1_threats": [{"id": t["id"], "title": t["title"], "key": key_str(tkey(t))} for t in blocking_t1],
        "new_findings": [slim(f) for f in new],
        "escalated": [{**slim(f), "was": p["severity"]} for f, p in escalated],
        "waived": [slim(f) for f in waived],
        "resolved": [slim(f) for f in resolved],
        "current_keys": sorted(key_str(fkey(f)) for f in cur["findings"]),
        "current_loose_keys": sorted(key_str(loose_key(f)) for f in cur["findings"]),
    }
    (out / "gate.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (out / "gate.md").write_text(render_md(result), encoding="utf-8")
    print(render_md(result))

    if not passed and not args.no_fail:
        sys.exit(1)


def slim(f):
    return {"id": f["id"], "title": f["title"], "severity": f["severity"], "tier": f["tier"],
            "cvss_score": f.get("cvss_score"), "cwe": f.get("cwe"), "component": f.get("component"),
            "effort": f.get("effort"), "evidence_files": f.get("evidence_files", []),
            "key": key_str(fkey(f)), "loose_key": key_str(loose_key(f))}


def render_md(r):
    status = "PASS" if r["pass"] else "FAIL"
    lines = [MARKER, f"### Threat model gate: {status}", "",
             f"Compared against baseline `{r['baseline_commit']}`; analysed `{r['current_commit']}`. "
             f"Fails on new: {', '.join(r['fail_on'])} findings or Tier 1 threats.", ""]
    for e in r["errors"]:
        lines.append(f"- **Error:** {e}")

    def table(title, rows):
        if not rows:
            return
        lines.extend([f"**{title}**", "", "| Finding | Severity | Tier | CWE | Component |", "|---|---|---|---|---|"])
        for f in rows:
            lines.append(f"| {f['id']}: {f['title']} | {f['severity']} | T{f['tier']} | {f.get('cwe') or ''} | {f.get('component') or ''} |")
        lines.append("")

    table("Blocking findings", r["blocking_findings"])
    if r["blocking_tier1_threats"]:
        lines.extend(["**New Tier 1 threats**", ""])
        lines.extend(f"- {t['id']}: {t['title']}" for t in r["blocking_tier1_threats"])
        lines.append("")
    table("Other new findings (not blocking)",
          [f for f in r["new_findings"] if f not in r["blocking_findings"] and f not in r["waived"]])
    table("Waived", r["waived"])
    if r["resolved"]:
        lines.append(f"Resolved vs baseline: {', '.join(f['id'] for f in r['resolved'])}")
        lines.append("")
    if r["notes"]:
        lines.append("<details><summary>Notes</summary>\n")
        lines.extend(f"- {n}" for n in r["notes"])
        lines.append("\n</details>")
    lines.append("\nAI-generated analysis; findings are advisory input to review. "
                 "To accept a risk, add an expiring entry to `threat-model/waivers.json` (security owner approval).")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()
