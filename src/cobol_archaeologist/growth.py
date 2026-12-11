"""A17: the first rules past the 21, on programs written for them.

Three rules (KYC 65(2) CKYCR upload, KYC 67 stale instruments, card 79
notice of changed terms) and nine programs in ``data/programs/growth``,
three per rule: one written to conform and two with a defect. Their
bindings are in ``data/growth/bindings``, apart from ``data/bindings``, so
the frozen A10, A13 and A15 populations do not change.

``data/growth/key.json`` says what defect each program was written with;
it was committed before detection ran. Detection is A7's, unchanged: bind,
sweep, prove, classify. The score is whether each program with a defect
has a proven finding of the intended class, and whether any program
without one has a proven finding.

    python -m cobol_archaeologist.growth
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from cobol_archaeologist import detect

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "growth"
BINDINGS = OUT / "bindings"


def bindings() -> list[Path]:
    return sorted(BINDINGS.glob("*.json"))


def score(results: list[dict[str, Any]], key: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for r in results:
        name = Path(r["program"]).stem
        intended = key["programs"][name]["defect"]
        classes = sorted({f["class"] for f in r["findings"]})
        rows.append(
            {
                "program": name,
                "rule": r["rule"],
                "intended": intended,
                "findings": len(r["findings"]),
                "classes": classes,
                "depends_on_reading": r["depends_on_reading"]["runs"],
                "found": bool(r["findings"]) if intended else None,
                "class_right": (intended in classes) if intended else None,
                "false_alarm": bool(r["findings"]) if not intended else None,
            }
        )
    defective = [r for r in rows if r["intended"]]
    clean = [r for r in rows if not r["intended"]]
    return {
        "defective": len(defective),
        "found": sum(r["found"] for r in defective),
        "class_right": sum(r["class_right"] for r in defective),
        "conformant": len(clean),
        "false_alarms": sum(r["false_alarm"] for r in clean),
        "rows": rows,
    }


def report(s: dict[str, Any]) -> str:
    lines = [
        "# A17: three new rules on nine new programs",
        "",
        (
            f"- Programs with a defect: {s['found']} of {s['defective']} found, "
            f"{s['class_right']} with the intended class."
        ),
        (
            f"- Programs without one: {s['false_alarms']} of {s['conformant']} "
            "with a proven finding."
        ),
        "",
        "| Program | Rule | Intended | Findings | Classes | Depends on reading (runs) |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in s["rows"]:
        lines.append(
            f"| {r['program']} | {r['rule']} | {r['intended'] or 'none'} | "
            f"{r['findings']} | {', '.join(r['classes']) or '-'} | "
            f"{r['depends_on_reading']} |"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    paths = [p for p in bindings() if not argv or p.stem in argv]
    results = [detect.detect(p) for p in paths]
    key = json.loads((OUT / "key.json").read_text(encoding="utf-8"))
    s = score(results, key)
    (OUT / "results.json").write_text(
        json.dumps({"results": results, "score": s}, indent=1) + "\n",
        encoding="utf-8",
    )
    (OUT / "results.md").write_text(report(s), encoding="utf-8")
    print(report(s))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
