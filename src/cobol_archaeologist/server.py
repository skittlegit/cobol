"""A10's MCP server: the only tools a blind session has.

    python -m cobol_archaeologist.server <private folder of the session>

It speaks MCP over stdio (JSON-RPC 2.0, one message per line) and offers two
tools on the programs of its session's manifest:

- ``run(program, inputs)``: for each input, the rule's outputs as the
  program prints them, whether it abended or refused the input, and the
  source lines the run executed.
- ``prove(program, inputs)``: the findings the rulebook proves from those
  runs.

A program's tools stay locked until the session has written
``claims/<PROGRAM>.json``; the first claim read is the one kept. At most
:data:`benchmark.RUNS` distinct inputs run per program. Every claim and
call is appended to ``ledger.jsonl`` in the private folder, which the
session cannot see. The manifest names each program's case (which variant
it is): the session never learns it.
"""

from __future__ import annotations

import json
import sys
import time
import traceback
from collections import defaultdict
from pathlib import Path
from typing import IO, Any

from cobol_archaeologist import benchmark, directed, prove

CLAIMS = ("breaks", "conforms", "unsure")
PROTOCOL = "2025-06-18"
_INPUTS = {
    "type": "object",
    "properties": {
        "program": {"type": "string", "description": "Program folder name"},
        "inputs": {
            "type": "array",
            "items": {"type": "object"},
            "description": "Rule inputs, one object per run",
        },
    },
    "required": ["program", "inputs"],
}
TOOLS = [
    {
        "name": "run",
        "description": (
            "Run the program under GnuCOBOL on each input. Returns, per input, "
            "the rule's outputs as the program printed them, whether it abended "
            "or refused the input, and the source lines it executed."
        ),
        "inputSchema": _INPUTS,
    },
    {
        "name": "prove",
        "description": (
            "Run the program on the inputs and return the findings the rulebook "
            "proves: runs whose outputs break every reading of the rule."
        ),
        "inputSchema": _INPUTS,
    },
]


class Bench:
    def __init__(self, private: Path):
        self.private = Path(private)
        self.manifest = json.loads((self.private / "manifest.json").read_text())
        self.folder = Path(self.manifest["folder"])
        self.path = self.private / "ledger.jsonl"
        self.targets: dict[str, prove.Target] = {}
        self.traced: dict[str, Any] = {}
        self.claims: dict[str, Any] = {}
        self.used: dict[str, set[str]] = defaultdict(set)
        if self.path.exists():  # a restarted server keeps its budget
            for line in self.path.read_text(encoding="utf-8").splitlines():
                e = json.loads(line)
                if e["event"] == "claim":
                    self.claims.setdefault(e["program"], e["claim"])
                elif e["event"] == "call":
                    for row in e["accepted"]:
                        self.used[e["program"]].add(_key(row))

    def log(self, entry: dict[str, Any]) -> None:
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"time": time.time(), **entry}, default=str) + "\n")

    def _unlock(self, program: str) -> str | None:
        if program in self.claims:
            return None
        path = self.folder / "claims" / f"{program}.json"
        try:
            claim = json.loads(path.read_text(encoding="utf-8"))
        except OSError:
            return f"Locked: write claims/{program}.json before running {program}."
        except ValueError:
            return f"claims/{program}.json is not valid JSON."
        if not isinstance(claim, dict) or claim.get("claim") not in CLAIMS:
            return f'claims/{program}.json needs "claim": one of {", ".join(CLAIMS)}.'
        self.claims[program] = claim
        self.log({"event": "claim", "program": program, "claim": claim})
        return None

    def _target(self, program: str) -> prove.Target:
        if program not in self.targets:
            row = self.manifest["programs"][program]
            case = benchmark.case_from_json(row)
            self.targets[program] = benchmark.target(case, Path(row["work"]))
        return self.targets[program]

    def _traced(self, program: str) -> Any:
        if program not in self.traced:
            t = self._target(program)
            self.traced[program] = t.interface.compile(
                t.program, t.include, t.modules, trace=True
            )
        return self.traced[program]

    def call(self, tool: str, args: dict[str, Any]) -> tuple[Any, bool]:
        """The tool's answer, and whether it is an error."""
        program, raw = args.get("program"), args.get("inputs")
        programs = sorted(self.manifest["programs"])
        if tool not in ("run", "prove"):
            return f"No tool {tool}.", True
        if program not in self.manifest["programs"]:
            return f"No program {program!r}; there are: {', '.join(programs)}.", True
        locked = self._unlock(program)
        if locked:
            return locked, True
        if not isinstance(raw, list):
            return "inputs must be a list of objects.", True
        t = self._target(program)
        names = sorted(v.name for v in t.rule.inputs)
        used = self.used[program]
        answers: list[dict[str, Any]] = []
        accepted: list[tuple[dict[str, Any], dict[str, Any], list[str]]] = []
        for row in raw:
            ok = directed.valid_inputs(t.rule, [row])
            if not ok:
                answers.append({"input": row, "error": f"must give exactly {names}"})
                continue
            full = t.binding.complete(t.rule, ok[0])
            if not t.rule.valid(full):
                answers.append({"input": row, "error": "not valid for the rule"})
                continue
            try:
                lines = t.interface.lines(full)
            except ValueError as exc:
                answers.append(
                    {"input": row, "error": f"the program cannot read it: {exc}"}
                )
                continue
            key = _key(row)
            if key not in used and len(used) >= benchmark.RUNS:
                answers.append({"input": row, "error": "run budget spent"})
                continue
            used.add(key)
            accepted.append((row, full, lines))
        if tool == "run":
            build = self._traced(program)
            for row, _full, lines in accepted:
                seen = t.interface.execute(build, lines)
                executed: dict[str, list[int]] = defaultdict(list)
                for file, line in sorted(set(seen.run.reached())):
                    executed[file].append(line)
                answers.append(
                    {
                        "input": row,
                        "outputs": prove._json(seen.outputs),
                        "abended": seen.abended,
                        "refused": seen.rejected,
                        "lines executed": dict(executed),
                    }
                )
        else:
            obs, _ = prove.observe(
                t.build, t.interface, t.rule, [a[1] for a in accepted]
            )
            check = prove.judge(t, obs)
            answers.append(
                {
                    "runs": check.runs,
                    "abends": check.abends,
                    "refused": check.rejected,
                    "findings": [
                        {
                            "proven": f.proven,
                            "kind": f.kind,
                            "inputs": prove._json(f.inputs),
                            "outputs": prove._json(f.outputs),
                            "required": f.required,
                        }
                        for f in check.findings
                    ],
                }
            )
        body = {"results": answers, "runs left": benchmark.RUNS - len(used)}
        self.log(
            {
                "event": "call",
                "tool": tool,
                "program": program,
                "inputs": raw,
                "accepted": [a[0] for a in accepted],
                "answer": body,
            }
        )
        return body, False


def _key(row: Any) -> str:
    return json.dumps(row, sort_keys=True)


def handle(bench: Bench, msg: dict[str, Any]) -> dict[str, Any] | None:
    """The response to one JSON-RPC message (None for a notification)."""
    mid, method = msg.get("id"), msg.get("method")
    if mid is None:
        return None
    params = msg.get("params") or {}
    if method == "initialize":
        result: Any = {
            "protocolVersion": params.get("protocolVersion", PROTOCOL),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "bench", "version": "1"},
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        try:
            body, error = bench.call(
                params.get("name", ""), params.get("arguments") or {}
            )
        except Exception as exc:  # noqa: BLE001 - the session sees it, the ledger keeps it
            bench.log(
                {"event": "crash", "params": params, "error": traceback.format_exc()}
            )
            body, error = f"Server error: {exc}", True
        text = body if isinstance(body, str) else json.dumps(body, indent=1)
        result = {"content": [{"type": "text", "text": text}], "isError": error}
    else:
        return {
            "jsonrpc": "2.0",
            "id": mid,
            "error": {"code": -32601, "message": f"no method {method}"},
        }
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def serve(bench: Bench, stdin: IO[str], stdout: IO[str]) -> None:
    for line in stdin:
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        response = handle(bench, msg)
        if response is not None:
            stdout.write(json.dumps(response) + "\n")
            stdout.flush()


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    out = sys.stdout
    sys.stdout = sys.stderr  # nothing but protocol on stdout
    serve(Bench(Path(argv[0])), sys.stdin, out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
