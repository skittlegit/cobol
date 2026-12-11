"""A18: the same runs on IBM Enterprise COBOL, to check the oracle.

Every verdict here rests on GnuCOBOL 3.2.0 with ``-std=ibm
-fbinary-truncate``. A mainframe could compute differently. This module
builds a package that replays chosen runs of every bound ACCEPT/DISPLAY
program under Enterprise COBOL on z/OS, and compares what comes back with
what GnuCOBOL printed.

Per program the cases are the witness of each proven finding, its nearest
passing run, the "depends on reading" example, and up to ``SWEEP`` sweep
inputs (boundary probes first). Each case is run here first; its ACCEPT
lines, its stdout and the outputs the rule reads are kept in
``data/mainframe/expected.json``.

On z/OS, ACCEPT from SYSIN moves the record's bytes into the item without
conversion. So each SYSIN record holds the item as the mainframe stores it:
zoned digits, the implied decimal point dropped, the sign overpunched on the
last digit. GnuCOBOL reads the same value from the text line
:func:`layout.encode` gives.

One job per program: compile and link (``IGYWCL``) its callees then itself,
with ``DYNAM,TRUNC(STD),NUMPROC(NOPFD)``. Then, per case, an IEBGENER step
prints a marker line and a run step reads the case's records. All output
goes to the job's spool, in step order, so one transcript per job splits
back into cases.

Programs left out, with the reason: those that read files (the batch
programs' files would need VSAM on the mainframe), an ACCEPT item that is
not DISPLAY or is longer than a SYSIN record, a called program whose name
does not fit a load-module member.

    python -m cobol_archaeologist.mainframe expected         # run cases here
    python -m cobol_archaeologist.mainframe kit OUT          # write the package
    python -m cobol_archaeologist.mainframe compare SPOOL    # score the transcripts
"""

from __future__ import annotations

import json
import re
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any

from cobol_archaeologist import cobc, detect, growth, prove, sweep
from cobol_archaeologist.bind import (
    Binding,
    RecordInterface,
    inputs_from_json,
    value_to_json,
)
from cobol_archaeologist.layout import Item, Pic, decode

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "mainframe"
SWEEP = 20  # sweep inputs per program, beyond the findings
RECORD = 80  # bytes in a SYSIN record
MARK = "@@CASE "
OPTIONS = "DYNAM,TRUNC(STD),NUMPROC(NOPFD)"
POSITIVE = "{ABCDEFGHI"  # 0-9 with a C (positive) zone, as ASCII
NEGATIVE = "}JKLMNOPQR"  # 0-9 with a D (negative) zone


# ------------------------------------------------------------ encodings


def zoned(item: Item, line: str) -> str:
    """The SYSIN record that puts ``line`` (an ACCEPT line for GnuCOBOL)
    into ``item`` on z/OS, as ASCII text the upload turns into EBCDIC."""
    if item.size > RECORD:
        raise ValueError(f"{item.name} is longer than a SYSIN record")
    if item.pic is None or item.pic.kind == "X":
        return line.ljust(RECORD)
    if item.pic.kind != "9" or item.usage != "DISPLAY":
        raise ValueError(f"{item.name}: ACCEPT moves bytes into a {item.usage} item")
    number = Decimal(line)
    scaled = number.scaleb(item.pic.scale)
    if scaled != scaled.to_integral_value():
        raise ValueError(f"{item.name} holds {item.pic.scale} decimals, got {line}")
    digits = str(abs(int(scaled))).rjust(item.pic.digits, "0")
    if len(digits) > item.pic.digits:
        raise ValueError(f"{line} has too many digits for {item.name}")
    if item.pic.signed:
        table = NEGATIVE if number < 0 else POSITIVE
        digits = digits[:-1] + table[int(digits[-1])]
    elif number < 0:
        raise ValueError(f"{item.name} is unsigned, got {line}")
    return digits.ljust(RECORD)


def unpunch(text: str) -> str:
    """A DISPLAY of a signed zoned number on z/OS shows the sign overpunched
    on the last digit; give it as digits and a trailing sign instead."""
    body = text.rstrip()
    if body and body[-1] in POSITIVE:
        return body[:-1] + str(POSITIVE.index(body[-1]))
    if body and body[-1] in NEGATIVE:
        return body[:-1] + str(NEGATIVE.index(body[-1])) + "-"
    return body


def _item(spec: dict[str, Any]) -> Item:
    pic = spec.get("pic")
    return Item(1, spec["field"], 0, pic=Pic(**pic) if pic else None)


def _canonical(spec: dict[str, Any], text: str, ibm: bool) -> str:
    """The value under one DISPLAY label, as text that compares across
    the two compilers: numbers by value, edited and text fields as shown."""
    item = _item(spec)
    if item.pic is not None and item.pic.kind == "9":
        if ibm:
            text = unpunch(text)
        try:
            return str(decode(item, text))
        except ValueError:
            return f"unreadable:{text.rstrip()}"
    return text.rstrip()


def outputs(
    display: dict[str, dict[str, Any]], stdout: str, ibm: bool = False
) -> dict[str, str]:
    """Each bound output, from the last line printed under its label. On
    z/OS a line may carry a carriage-control character first."""
    result: dict[str, str] = {}
    lines = stdout.splitlines()
    for name, spec in display.items():
        label = spec["label"]
        hits = []
        for line in lines:
            if line.startswith(label):
                hits.append(line[len(label) :])
            elif ibm and line[:1] in " 10-+" and line[1:].startswith(label):
                hits.append(line[1 + len(label) :])
        if hits:
            result[name] = _canonical(spec, hits[-1], ibm)
    return result


# ----------------------------------------------------------- the cases


def member(name: str) -> str:
    """A load-module member name (at most 8 characters) for a program."""
    if len(name) <= 8:
        return name
    return name[:7] + name[-1]


def _display(t: prove.Target) -> dict[str, dict[str, Any]]:
    spec: dict[str, dict[str, Any]] = {}
    for name, out in t.binding.display.items():
        item = t.interface.items[out["field"].upper()]
        pic = item.pic
        spec[name] = {
            "label": out["label"],
            "field": out["field"],
            "pic": (
                None
                if pic is None
                else {
                    "kind": pic.kind,
                    "digits": pic.digits,
                    "scale": pic.scale,
                    "signed": pic.signed,
                }
            ),
        }
    return spec


def program_cases(path: Path, result: dict[str, Any] | None) -> dict[str, Any]:
    """The cases of one bound program, run under GnuCOBOL; or the reason it
    is left out (``excluded``)."""
    binding = Binding.load(path, detect.ROOT)
    program = detect.program_of(path.stem)
    name = program.stem
    if binding.corpus or binding.records:
        return {"program": name, "excluded": "reads files"}
    t = prove.target(binding, program, [program.parent, detect.SEED])
    if isinstance(t.interface, RecordInterface):
        return {"program": name, "excluded": "reads files"}
    callees = [m.stem.upper() for m in t.modules]
    rel = {m.stem.upper(): m for m in t.modules}
    long = [c for c in callees if len(c) > 8]
    if long:
        return {"program": name, "excluded": f"calls {long[0]}: name over 8"}
    items = [t.interface.items[line["field"].upper()] for line in binding.accept]
    for item in items:
        if item.size > RECORD:
            return {"program": name, "excluded": f"{item.name} over {RECORD} bytes"}
        if item.pic is not None and item.pic.kind == "9" and item.usage != "DISPLAY":
            return {"program": name, "excluded": f"{item.name} is {item.usage}"}

    chosen: list[tuple[str, dict[str, Any]]] = []
    for f in (result or {}).get("findings", []):
        chosen.append(("finding", f["inputs"]))
        if f.get("neighbour"):
            chosen.append(("neighbour", f["neighbour"]["inputs"]))
    example = ((result or {}).get("depends_on_reading") or {}).get("example")
    if example:
        chosen.append(("reading", example["inputs"]))
    source = program.read_text(encoding="utf-8")
    swept = sweep.inputs(t.rule, source, binding.bound_inputs())

    cases: list[dict[str, Any]] = []
    seen: set[tuple[str, ...]] = set()
    display = _display(t)

    def add(kind: str, x: dict[str, Any]) -> bool:
        full = binding.complete(t.rule, x)
        if not t.rule.valid(full):
            return False
        try:
            lines = t.interface.lines(full)
            records = [zoned(i, line) for i, line in zip(items, lines, strict=True)]
        except ValueError:
            return False
        if tuple(lines) in seen:
            return False
        seen.add(tuple(lines))
        seen_run = t.interface.execute(t.build, lines)
        cases.append(
            {
                "case": len(cases) + 1,
                "kind": kind,
                "inputs": {k: value_to_json(v) for k, v in full.items()},
                "lines": lines,
                "records": [r.rstrip() for r in records],
                "stdout": seen_run.run.stdout,
                "outputs": outputs(display, seen_run.run.stdout),
                "abended": seen_run.abended,
                "rejected": seen_run.rejected,
            }
        )
        return True

    for kind, raw in chosen:
        add(kind, inputs_from_json(t.rule, [raw])[0])
    taken = 0
    for x in swept:
        if taken >= SWEEP:
            break
        taken += add("sweep", x)
    return {
        "program": name,
        "member": member(name),
        "folder": str(program.parent.relative_to(ROOT)).replace("\\", "/"),
        "rule": t.rule.id,
        "callees": callees,
        "sources": {
            name: str(path.relative_to(ROOT)).replace("\\", "/")
            for name, path in sorted(
                {
                    **rel,
                    **{
                        c.stem.upper(): c
                        for text in [source, *(m.read_text() for m in t.modules)]
                        for c in cobc._copybooks(text, t.include)
                    },
                }.items()
            )
        },
        "rejects": binding.rejects,
        "display": display,
        "cases": cases,
    }


def _results(path: Path) -> dict[str, dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data["results"] if isinstance(data, dict) else data
    return {Path(r["program"]).stem: r for r in rows}


def expected() -> dict[str, Any]:
    """A7's bound programs, then A17's and A19's (each with its frozen run)."""
    batches = [(detect.bindings(), detect.OUT)] + [
        (growth.bindings(b), growth.BATCHES[b]) for b in ("A17", "A19")
    ]
    programs = []
    for paths, out in batches:
        results = _results(out / "results.json")
        programs += [program_cases(p, results.get(p.stem)) for p in paths]
    members = [p["member"] for p in programs if "member" in p]
    if len(set(members)) != len(members):
        raise RuntimeError("two programs share a member name")
    return {
        "compiler": "IBM Enterprise COBOL for z/OS 6.x",
        "options": OPTIONS,
        "gnucobol": list(cobc.FLAGS),
        "programs": programs,
    }


# ------------------------------------------------------------- the kit


def job(p: dict[str, Any]) -> str:
    """The JCL for one program: build its callees and itself, then run
    every case behind a marker."""
    m = p["member"]
    out = [f"//{m} JOB 1,NOTIFY=&SYSUID,MSGLEVEL=(1,1),REGION=0M"]
    for i, name in enumerate([*p["callees"], m], start=1):
        out += [
            f"//B{i} EXEC IGYWCL,PARM.COBOL='{OPTIONS}'",
            f"//COBOL.SYSIN DD DSN=&SYSUID..CBL({name}),DISP=SHR",
            "//COBOL.SYSLIB DD DSN=&SYSUID..CBL,DISP=SHR",
            f"//LKED.SYSLMOD DD DSN=&SYSUID..LOAD({name}),DISP=SHR",
        ]
    for case in p["cases"]:
        n = f"R{case['case']:03d}"
        out += [
            f"//{n}A EXEC PGM=IEBGENER,COND=EVEN",
            "//SYSPRINT DD DUMMY",
            "//SYSIN DD DUMMY",
            "//SYSUT1 DD *",
            f"{MARK}{case['case']:03d}",
            "/*",
            "//SYSUT2 DD SYSOUT=*",
            f"//{n}B EXEC PGM={m},COND=EVEN",
            "//STEPLIB DD DSN=&SYSUID..LOAD,DISP=SHR",
            "//SYSOUT DD SYSOUT=*",
            "//SYSIN DD DATA,DLM=$$",
            *case["records"],
            "$$",
        ]
    if 2 * len(p["callees"]) + 2 + 2 * len(p["cases"]) > 255:
        raise ValueError(f"{m}: more than 255 steps")
    return "\n".join(out) + "\n"


RUN_PS1 = r"""# Upload the sources, submit one job per program, keep each job's spool.
# Needs Zowe CLI with a z/OSMF profile (IBM Z Xplore: see README.md).
$ErrorActionPreference = "Stop"
if (-not $env:ZOWE_HLQ) { throw "Set ZOWE_HLQ to your user ID first" }
zowe zos-files upload dir-to-pds "$PSScriptRoot\cbl" "$env:ZOWE_HLQ.CBL"
New-Item -ItemType Directory -Force "$PSScriptRoot\spool" | Out-Null
Get-ChildItem "$PSScriptRoot\jcl\*.jcl" | ForEach-Object {
    $out = Join-Path "$PSScriptRoot\spool" ($_.BaseName + ".txt")
    if (Test-Path $out) { return }
    Write-Host "submitting $($_.BaseName)"
    zowe zos-jobs submit local-file $_.FullName --view-all-spool-content | Out-File -Encoding utf8 $out
}
"""

README = """# The mainframe check (A18)

Every finding in this project was proven under GnuCOBOL. This package runs
the same inputs under IBM Enterprise COBOL on z/OS, so a difference in
arithmetic, truncation or sign handling would show up as a case whose
outputs differ.

{n} programs, {cases} cases. Each case is a SYSIN deck and the outputs
GnuCOBOL gave on it (`data/mainframe/expected.json` in the repository).

## What you need

- A z/OS user ID with Enterprise COBOL. IBM Z Xplore is free: sign up at
  https://www.ibm.com/z/resources/zxplore and finish its first VS Code and
  Zowe challenges. They leave you a working Zowe CLI profile and the data
  sets `<userid>.CBL` (PDS, FB 80) and `<userid>.LOAD` (load library).
  The jobs use exactly those two.
- Zowe CLI on this machine (`npm install -g @zowe/cli`), with the default
  z/OSMF profile pointing at your system.

## Run it

In PowerShell, from this folder:

```powershell
$env:ZOWE_HLQ = "Z12345"      # your user ID
.\\run.ps1
```

It uploads `cbl\\` into `<userid>.CBL` as members (programs, their callees
and copybooks), submits `jcl\\<member>.jcl` one at a time and saves each
job's spool to `spool\\<member>.txt`. A job already saved is skipped, so the
script can be rerun after a quota stop. Each job compiles with
`{options}` and runs every case of one program behind a marker line.

## Then

Copy the `spool` folder back next to this README (or leave it here) and
tell Claude. The comparison is

```
python -m cobol_archaeologist.mainframe compare <this folder>/spool
```

and writes `data/mainframe/results.json` and `results.md`.

## Programs left out

{excluded}
"""


def kit(data: dict[str, Any], out: Path) -> None:
    """Write the package: sources renamed to their members, JCL, the run
    script and its README."""
    out.mkdir(parents=True, exist_ok=True)
    (out / "cbl").mkdir(exist_ok=True)
    (out / "jcl").mkdir(exist_ok=True)
    kept = [p for p in data["programs"] if "cases" in p]
    for p in kept:
        folder = ROOT / p["folder"]
        sources = {p["member"]: folder / f"{p['program']}.cbl"}
        sources.update({k: ROOT / v for k, v in p["sources"].items()})
        for name, src in sources.items():
            if len(name) > 8:
                raise ValueError(f"{name}: member name over 8")
            (out / "cbl" / f"{name}.cbl").write_text(
                src.read_text(encoding="utf-8"), encoding="utf-8", newline="\n"
            )
        (out / "jcl" / f"{p['member']}.jcl").write_text(
            job(p), encoding="utf-8", newline="\n"
        )
    (out / "run.ps1").write_text(RUN_PS1, encoding="utf-8")
    excluded = [p for p in data["programs"] if "excluded" in p]
    (out / "README.md").write_text(
        README.format(
            n=len(kept),
            cases=sum(len(p["cases"]) for p in kept),
            options=data["options"],
            excluded="\n".join(f"- {p['program']}: {p['excluded']}" for p in excluded)
            or "None.",
        ),
        encoding="utf-8",
    )


# ------------------------------------------------------------- compare


def split(transcript: str) -> dict[int, str]:
    """A job's spool, cut at each case marker: the case's own output is
    what follows its marker, up to the next one."""
    parts: dict[int, str] = {}
    current: int | None = None
    buf: list[str] = []
    for line in transcript.splitlines():
        hit = re.match(r"^.?" + re.escape(MARK) + r"(\d{3})\s*$", line)
        if hit:
            if current is not None:
                parts[current] = "\n".join(buf)
            current, buf = int(hit[1]), []
        elif current is not None:
            buf.append(line)
    if current is not None:
        parts[current] = "\n".join(buf)
    return parts


def _abended(text: str) -> bool:
    return bool(re.search(r"\bCEE\d{4}S\b|\bABEND\b|\bIEW\d{4}[ES]\b", text))


def compare(data: dict[str, Any], spool: Path) -> dict[str, Any]:
    """Score each case: ``same`` when every bound output and the refusal
    match, ``differs`` otherwise, ``abended`` or ``missing`` when z/OS gave
    no usable output."""
    rows: list[dict[str, Any]] = []
    for p in data["programs"]:
        if "cases" not in p:
            continue
        path = spool / f"{p['member']}.txt"
        parts = (
            split(path.read_text(encoding="utf-8", errors="replace"))
            if path.is_file()
            else {}
        )
        for case in p["cases"]:
            text = parts.get(case["case"])
            row = {"program": p["program"], "case": case["case"], "kind": case["kind"]}
            if text is None:
                row["result"] = "missing"
            else:
                got = outputs(p["display"], text, ibm=True)
                rejected = any(
                    line.lstrip(" 10-+").startswith(prefix) or line.startswith(prefix)
                    for line in text.splitlines()
                    for prefix in p["rejects"]
                )
                if got == case["outputs"] and rejected == case["rejected"]:
                    row["result"] = "same"
                elif _abended(text) and not got:
                    row["result"] = "abended"
                else:
                    row["result"] = "differs"
                    row["expected"] = case["outputs"]
                    row["got"] = got
            rows.append(row)
    count = {
        k: sum(r["result"] == k for r in rows)
        for k in ("same", "differs", "abended", "missing")
    }
    findings = [r for r in rows if r["kind"] == "finding"]
    return {
        "cases": len(rows),
        **count,
        "findings": len(findings),
        "findings_same": sum(r["result"] == "same" for r in findings),
        "rows": rows,
    }


def report(scores: dict[str, Any]) -> str:
    lines = [
        "# A18: the mainframe check",
        "",
        (
            f"{scores['cases']} cases: {scores['same']} same, {scores['differs']} "
            f"differ, {scores['abended']} abended, {scores['missing']} missing."
        ),
        (
            f"Finding witnesses: {scores['findings_same']} of {scores['findings']} "
            "give the same outputs on z/OS."
        ),
        "",
    ]
    bad = [r for r in scores["rows"] if r["result"] != "same"]
    if bad:
        lines += [
            "| Program | Case | Kind | Result | Expected | Got |",
            "|---|---|---|---|---|---|",
        ]
        for r in bad:
            lines.append(
                f"| {r['program']} | {r['case']} | {r['kind']} | {r['result']} "
                f"| {r.get('expected', '')} | {r.get('got', '')} |"
            )
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    path = OUT / "expected.json"
    if argv[0] == "expected":
        OUT.mkdir(parents=True, exist_ok=True)
        data = expected()
        path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
        kept = [p for p in data["programs"] if "cases" in p]
        print(f"{len(kept)} programs, {sum(len(p['cases']) for p in kept)} cases")
        return 0
    data = json.loads(path.read_text(encoding="utf-8"))
    if argv[0] == "kit":
        kit(data, Path(argv[1]))
        return 0
    if argv[0] == "compare":
        scores = compare(data, Path(argv[1]))
        (OUT / "results.json").write_text(json.dumps(scores, indent=1) + "\n")
        (OUT / "results.md").write_text(report(scores))
        print(report(scores))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
