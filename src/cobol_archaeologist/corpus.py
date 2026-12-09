"""Corpus programs, compiled with what they call and run on files.

A harness spec (``data/harness/<corpus>.json``) names the corpus root, its
copybook folders, the shipped sample data for each DD name with the copybook
record that lays it out, and per batch program a JCL PARM or small text files
it reads. ``Corpus.run`` compiles a program with the programs it calls (and a
PARM driver when it takes one), builds its files and runs it.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Any

from cobol_archaeologist import cobc, files
from cobol_archaeologist.layout import Item, fields

ROOT = Path(__file__).resolve().parents[2]
SPECS = ROOT / "data" / "harness"


@dataclass
class Outcome:
    program: str
    build: cobc.Build
    run: cobc.Run
    defs: dict[str, files.FileDef]

    def records(self, select: str) -> list[bytes]:
        """Records of a file after the run (input files keep what they had)."""
        return files.read(self.defs[select], {**self.inputs, **self.run.files})

    inputs: dict[str, bytes] | None = None


class Corpus:
    def __init__(self, name: str):
        self.spec: dict[str, Any] = json.loads((SPECS / f"{name}.json").read_text())
        self.root = ROOT / self.spec["root"]
        self.include = [self.root / c for c in self.spec["copybooks"]]

    def available(self) -> bool:
        return self.root.is_dir()

    def program(self, name: str) -> Path:
        folder = self.root / self.spec["programs"]
        return next(p for p in folder.iterdir() if p.stem.upper() == name.upper())

    @cached_property
    def _layouts(self) -> dict[str, Item]:
        return {
            dd: self.record(entry["copybook"], entry["record"])
            for dd, entry in self.spec["data"].items()
        }

    def record(self, copybook: str, name: str) -> Item:
        """The record ``name`` laid out by ``copybook``."""
        text = (self.root / "cpy" / copybook).read_text(errors="replace")
        source = f"       DATA DIVISION.\n{text}\n       PROCEDURE DIVISION.\n"
        return fields(source)[name]

    def layout(self, dd: str) -> Item:
        return self._layouts[dd]

    def definitions(self, name: str) -> dict[str, files.FileDef]:
        """Files of the program and of every program it calls."""
        program = self.program(name)
        defs: dict[str, files.FileDef] = {}
        for path in [program, *cobc.callees(program)]:
            text = path.read_text(encoding="utf-8", errors="replace")
            defs.update(files.definitions(text, self.include))
        return defs

    def shipped(self, defs: dict[str, files.FileDef]) -> dict[str, list[bytes]]:
        """The sample data for every file that has some, signs made native."""
        out = {}
        for select, defn in defs.items():
            entry = self.spec["data"].get(defn.assign)
            if entry is None:
                continue
            rows = files.text_records((self.root / entry["file"]).read_bytes())
            out[select] = [
                files.native_signs(r, self.layout(defn.assign)) for r in rows
            ]
        return out

    def build(
        self,
        name: str,
        trace: bool = False,
        program: Path | None = None,
        flags: tuple[str, ...] = cobc.FLAGS,
        include: list[Path] | None = None,
    ) -> cobc.Build:
        """The program (or ``program``, a variant of it, with copybooks first
        from ``include``) with what it calls, and a PARM driver if it takes a
        PARM. A spec may add lexical flags (a tab width) for one program."""
        spec = self.spec["batch"].get(name, {})
        original = self.program(name)
        program = program or original
        modules = cobc.callees(program, [original.parent])
        flags = (*flags, *spec.get("flags", ()))
        include = include or self.include
        if "parm" in spec:
            return cobc.compile_program(
                cobc.parm_driver(program),
                include,
                flags=flags,
                trace=trace,
                modules=[program, *modules],
            )
        return cobc.compile_program(
            program, include, flags=flags, trace=trace, modules=modules
        )

    def run(
        self,
        name: str,
        records: dict[str, list[bytes]] | None = None,
        lines: list[str] | None = None,
        trace: bool = False,
        timeout: float = 60,
    ) -> Outcome:
        """Run a batch program on its shipped data, with ``records`` (by
        SELECT name) replacing any file's data."""
        spec = self.spec["batch"].get(name, {})
        build = self.build(name, trace)
        if not build.ok:
            raise RuntimeError(f"{name} does not compile: {build.messages}")
        defs = self.definitions(name)
        data = {**self.shipped(defs), **(records or {})}
        inputs = files.prepare(defs, data)
        for dd, text in spec.get("text", {}).items():
            inputs[dd] = text.encode()
        lines = list(lines or [])
        if "parm" in spec:
            lines.insert(0, spec["parm"])
        run = cobc.run(build, lines=lines, files=inputs, timeout=timeout)
        return Outcome(name, build, run, defs, inputs)
