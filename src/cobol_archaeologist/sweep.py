"""The mechanical sweep: inputs at the rule's boundaries and the code's constants.

Start from the rule's probes (inputs at its decision boundaries), then vary
one input at a time over its candidates: the rule's thresholds and the
program's numeric constants, each with its neighbours, plus small and large
values. Deterministic, and capped at a run budget.
"""

from __future__ import annotations

import random
import re
from decimal import Decimal
from typing import Any

from cobol_archaeologist.rules import Rule, Var

BUDGET = 3000

_NUMBER = re.compile(r"(?<![\w.-])(\d+(?:\.\d+)?|\.\d+)(?![\w-])")
_STEP = {"int": Decimal(1), "amount": Decimal("0.01"), "pct": Decimal("0.01")}


def constants(source: str) -> set[Decimal]:
    """Numeric literals in the program's code: comments, strings, level
    numbers, PICTURE strings and OCCURS counts excluded."""
    found: set[Decimal] = set()
    for line in source.splitlines():
        if len(line) > 6 and line[6] in "*/":
            continue
        code = re.sub(r"'[^']*'|\"[^\"]*\"", " ", line[7:72])
        code = re.sub(r"^\s*\d{1,2}\s+", " ", code)
        code = re.sub(
            r"\bPIC(?:TURE)?\s+(?:IS\s+)?\S+", " ", code, flags=re.IGNORECASE
        )
        code = re.sub(r"\bOCCURS\s+\d+", " ", code, flags=re.IGNORECASE)
        found |= {Decimal(match[1]) for match in _NUMBER.finditer(code)}
    return found


def candidates(var: Var, rule: Rule, program_constants: set[Decimal]) -> list[Any]:
    if var.kind == "bool":
        return [False, True]
    if var.kind == "enum":
        return list(var.values)
    if var.kind not in _STEP:
        return []
    step = _STEP[var.kind]
    marks = [Decimal(str(m)) for m in rule.marks.get(var.name, ())]
    centres = set(marks) | program_constants | {Decimal(0)}
    values = {c + d for c in centres for d in (-step, Decimal(0), step)}
    values |= {Decimal(1), Decimal(100), Decimal(9999)}
    if var.kind == "int":
        values = {v for v in values if v == v.to_integral_value()}
        return sorted(int(v) for v in values if v >= 0)
    return sorted(v.quantize(step) for v in values if v >= 0)


def inputs(
    rule: Rule,
    source: str,
    bound: set[str] | None = None,
    budget: int = BUDGET,
    seed: int = 0,
) -> list[dict[str, Any]]:
    """Sweep inputs for ``rule`` on a program with ``source``. Only inputs
    in ``bound`` (the ones the program reads) are varied."""
    program_constants = constants(source)
    probes = [p for p in rule.probes() if rule.valid(p)]
    varied = [v for v in rule.inputs if bound is None or v.name in bound]
    seen: set[tuple] = set()
    out: list[dict[str, Any]] = []

    def add(x: dict[str, Any]) -> None:
        key = tuple(sorted((k, str(v)) for k, v in x.items()))
        if key not in seen and rule.valid(x):
            seen.add(key)
            out.append(x)

    for probe in probes:
        add(probe)
    extra: list[dict[str, Any]] = []
    for probe in probes:
        for var in varied:
            for value in candidates(var, rule, program_constants):
                extra.append({**probe, var.name: value})
    for x in extra:
        add(x)
    if len(out) > budget:
        head = out[: len(probes)]
        rest = out[len(probes) :]
        random.Random(seed).shuffle(rest)
        out = (head + rest)[:budget]
    return out
