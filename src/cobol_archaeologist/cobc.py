"""GnuCOBOL: the behaviour oracle.

Compiles a program once per (source, copybooks, flags, compiler) and runs the
build in a fresh directory with given input lines, input files and a fixed
clock. GnuCOBOL decides what a program does; it is never used as the parser.

Flags approximate a default IBM Enterprise COBOL shop:
``-std=ibm`` (IBM arithmetic, including truncated intermediate decimals) plus
``-fbinary-truncate`` (IBM's default TRUNC(STD): binary fields truncate to
their PICTURE digits). Every result records the flags it ran under.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

VERSION_OF_RECORD = (3, 2, 0)
FLAGS = ("-std=ibm", "-fbinary-truncate")
# Default fixed clock, full YYYYMMDDHHMMSS form. GnuCOBOL fixes the date and
# the time to the second; hundredths of a second stay live.
DEFAULT_CLOCK = "20270401120000"
RUN_TIMEOUT_S = 10.0
COMPILE_TIMEOUT_S = 60.0

_REPO_ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = _REPO_ROOT / "build" / "cobc"
_COPY_RE = re.compile(r"\bCOPY\s+['\"]?([A-Za-z0-9_-]+)", re.IGNORECASE)
_COPY_EXTS = ("", ".cpy", ".CPY", ".cbl", ".CBL")


class CobcError(RuntimeError):
    """cobc is missing or not a supported version."""


@dataclass(frozen=True)
class Build:
    ok: bool
    exe: Path | None
    key: str
    flags: tuple[str, ...]
    messages: str = ""


@dataclass(frozen=True)
class Run:
    stdout: str
    stderr: str
    exit_code: int | None
    timed_out: bool
    clock: str
    flags: tuple[str, ...]
    files: dict[str, bytes] = field(default_factory=dict)


def find_cobc() -> str:
    binary = os.environ.get("COBC") or shutil.which("cobc")
    if not binary:
        raise CobcError("cobc not found: install GnuCOBOL 3.2.0 (run inside WSL)")
    return binary


@cache
def version() -> tuple[int, int, int]:
    """The installed GnuCOBOL version; it must be 3.x and at least 3.1.2."""
    out = subprocess.run(
        [find_cobc(), "--version"],
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
    ).stdout
    match = re.search(r"GnuCOBOL\)?\s+(\d+)\.(\d+)(?:\.(\d+))?", out)
    if match is None:
        raise CobcError(f"not GnuCOBOL: {out.splitlines()[:1]}")
    found = (int(match[1]), int(match[2]), int(match[3] or 0))
    if not (3, 1, 2) <= found < (4, 0, 0):
        raise CobcError(f"unsupported GnuCOBOL {found}; need >=3.1.2,<4")
    return found


def _copybooks(source: str, include: list[Path]) -> list[Path]:
    """Copybook files the source names, following nested COPYs."""
    found: list[Path] = []
    seen: set[str] = set()
    pending = [source]
    while pending:
        text = pending.pop()
        for name in _COPY_RE.findall(text):
            if name.upper() in seen:
                continue
            seen.add(name.upper())
            for directory in include:
                hit = next(
                    (
                        directory / (name + ext)
                        for ext in _COPY_EXTS
                        if (directory / (name + ext)).is_file()
                    ),
                    None,
                )
                if hit is not None:
                    found.append(hit)
                    pending.append(hit.read_text(encoding="utf-8", errors="replace"))
                    break
    return found


def build_key(source: str, include: list[Path], flags: tuple[str, ...]) -> str:
    digest = hashlib.sha256()
    digest.update(".".join(map(str, version())).encode())
    digest.update("\0".join(flags).encode())
    digest.update(source.encode("utf-8"))
    for path in _copybooks(source, include):
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()[:24]


def compile_program(
    path: Path,
    include: list[Path] | None = None,
    flags: tuple[str, ...] = FLAGS,
) -> Build:
    """Compile ``path`` to an executable, reusing the cached build if the
    source, its copybooks, the flags and the compiler are unchanged."""
    path = Path(path)
    include = [path.parent, *(include or [])]
    source = path.read_text(encoding="utf-8", errors="replace")
    key = build_key(source, include, flags)
    out_dir = CACHE_DIR / key
    exe = out_dir / "prog"
    if exe.is_file():
        return Build(ok=True, exe=exe, key=key, flags=flags)
    failed = out_dir / "FAILED"
    if failed.is_file():
        return Build(
            ok=False, exe=None, key=key, flags=flags, messages=failed.read_text()
        )
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="cobc_") as tmp:
        target = Path(tmp) / "prog"
        args = [find_cobc(), "-x", *flags, "-o", str(target)]
        for directory in include:
            args += ["-I", str(directory)]
        proc = subprocess.run(
            [*args, str(path)],
            check=False,
            capture_output=True,
            text=True,
            timeout=COMPILE_TIMEOUT_S,
            env=_env(None),
        )
        messages = _clean_messages(proc.stdout + proc.stderr)
        if proc.returncode != 0 or not target.is_file():
            failed.write_text(messages)
            return Build(ok=False, exe=None, key=key, flags=flags, messages=messages)
        shutil.move(str(target), exe)
    return Build(ok=True, exe=exe, key=key, flags=flags, messages=messages)


def _clean_messages(text: str) -> str:
    # gcc's _FORTIFY_SOURCE redefinition notice comes from the distro's cobc
    # build, not from the program.
    keep = [
        line
        for line in text.splitlines()
        if "_FORTIFY_SOURCE" not in line and "previous definition" not in line
    ]
    return "\n".join(keep)


def _env(clock: str | None) -> dict[str, str]:
    """A fixed, minimal environment: no inherited COB_* settings."""
    env = {"PATH": os.environ.get("PATH", os.defpath), "LANG": "C", "LC_ALL": "C"}
    for var in ("HOME", "TMPDIR", "SystemRoot"):
        if var in os.environ:
            env[var] = os.environ[var]
    if clock is not None:
        env["COB_CURRENT_DATE"] = clock
    return env


def run(
    build: Build,
    lines: list[str] | None = None,
    files: dict[str, bytes] | None = None,
    clock: str = DEFAULT_CLOCK,
    timeout: float = RUN_TIMEOUT_S,
) -> Run:
    """Run a build in a fresh directory. ``lines`` feed ACCEPT, one per line;
    ``files`` are placed in the directory first. Returns output and every file
    the program created or changed."""
    if not build.ok or build.exe is None:
        raise ValueError(f"cannot run a failed build: {build.messages}")
    if not re.fullmatch(r"\d{14}", clock):
        raise ValueError(f"clock must be YYYYMMDDHHMMSS, got {clock!r}")
    files = files or {}
    stdin = "".join(line + "\n" for line in (lines or []))
    with tempfile.TemporaryDirectory(prefix="run_") as tmp:
        root = Path(tmp)
        for name, data in files.items():
            if Path(name).name != name:
                raise ValueError(f"input file must be a plain name: {name!r}")
            (root / name).write_bytes(data)
        proc = subprocess.Popen(
            [str(build.exe)],
            cwd=root,
            env=_env(clock),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            out, err = proc.communicate(stdin.encode(), timeout=timeout)
            timed_out = False
        except subprocess.TimeoutExpired:
            proc.kill()
            out, err = proc.communicate()
            timed_out = True
        written = {
            path.name: path.read_bytes()
            for path in sorted(root.iterdir())
            if path.is_file() and files.get(path.name) != path.read_bytes()
        }
    return Run(
        stdout=out.decode("utf-8", errors="replace"),
        stderr=err.decode("utf-8", errors="replace"),
        exit_code=None if timed_out else proc.returncode,
        timed_out=timed_out,
        clock=clock,
        flags=build.flags,
        files=written,
    )


def is_subprogram(build: Build) -> bool:
    """True when the build failed only because the program takes USING
    parameters: it is a called module, linked into its caller when run."""
    return not build.ok and "has USING clause" in build.messages


def syntax_ok(path: Path, include: list[Path] | None = None) -> bool:
    path = Path(path)
    args = [find_cobc(), "-fsyntax-only", *FLAGS]
    for directory in [path.parent, *(include or [])]:
        args += ["-I", str(directory)]
    proc = subprocess.run(
        [*args, str(path)],
        check=False,
        capture_output=True,
        timeout=COMPILE_TIMEOUT_S,
        env=_env(None),
    )
    return proc.returncode == 0


def check(paths: list[Path]) -> int:
    """Compile every program under ``paths``; print one line per program.
    Returns the number that fail to compile as a program or a module."""
    programs = sorted(
        p for root in paths for p in (root.glob("*.cbl") if root.is_dir() else [root])
    )
    failed = 0
    for program in programs:
        build = compile_program(program)
        if build.ok:
            print(f"ok      {program}")
        elif is_subprogram(build) and syntax_ok(program):
            print(f"module  {program}")
        else:
            failed += 1
            first = next(
                (line for line in build.messages.splitlines() if "error" in line),
                build.messages.splitlines()[0] if build.messages else "",
            )
            print(f"FAIL    {program}: {first}")
    print(f"{len(programs) - failed}/{len(programs)} compile as a program or module")
    return failed


if __name__ == "__main__":
    sys.exit(1 if check([Path(arg) for arg in sys.argv[1:]]) else 0)
