#!/usr/bin/env python3
"""Audit recovered Python 3.14 bytecode/source without executing the app."""
from __future__ import annotations

import ast
import dis
import io
import json
import marshal
import re
import sys
from pathlib import Path
from types import CodeType

HEADER_SIZE = 16
SUSPICIOUS = (
    re.compile(r"\bNone\s*\("),
    re.compile(r"\bTrue\s*\("),
    re.compile(r"\ball\s+is\s+all\b"),
    re.compile(r"#\s*WARNING:\s*Decompyle incomplete"),
)


def nested_code(code: CodeType):
    yield code
    for value in code.co_consts:
        if isinstance(value, CodeType):
            yield from nested_code(value)


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "recovery")
    pyc_root = root / "pyc"
    source_root = root / "source"
    dis_root = root / "disassembly"
    dis_root.mkdir(parents=True, exist_ok=True)
    records = []
    for pyc in sorted(pyc_root.rglob("*.pyc")):
        rel = pyc.relative_to(pyc_root)
        raw = pyc.read_bytes()
        record = {"module": rel.as_posix(), "pycBytes": len(raw), "sourceParses": False,
                  "decompWarnings": [], "suspiciousSource": [], "disassembly": None}
        try:
            code = marshal.loads(raw[HEADER_SIZE:])
            if not isinstance(code, CodeType):
                raise TypeError("bytecode payload is not a code object")
            out = io.StringIO()
            for child in nested_code(code):
                out.write(f"\n### {child.co_qualname} @ {child.co_filename}:{child.co_firstlineno}\n")
                dis.dis(child, file=out, show_caches=True)
            target = dis_root / (str(rel).replace("/", "__") + ".dis")
            target.write_text(out.getvalue(), encoding="utf-8")
            record["disassembly"] = target.relative_to(root).as_posix()
        except Exception as exc:
            record["disassemblyError"] = f"{type(exc).__name__}: {exc}"
        src = source_root / rel.with_suffix(".py")
        if src.exists():
            text = src.read_text(encoding="utf-8", errors="replace")
            try:
                ast.parse(text)
                record["sourceParses"] = True
            except SyntaxError as exc:
                record["parseError"] = f"{exc.msg} at line {exc.lineno}"
            record["decompWarnings"] = [line.strip() for line in text.splitlines()
                                        if "Decompyle incomplete" in line]
            record["suspiciousSource"] = [
                {"line": n, "text": line.strip()}
                for n, line in enumerate(text.splitlines(), 1)
                if any(pattern.search(line) for pattern in SUSPICIOUS)
            ]
        records.append(record)
    report = {
        "python": sys.version,
        "moduleCount": len(records),
        "disassembled": sum(bool(x.get("disassembly")) for x in records),
        "sourceParseCount": sum(x["sourceParses"] for x in records),
        "modules": records,
    }
    (root / "audit-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("python", "moduleCount", "disassembled", "sourceParseCount")}, indent=2))
    return 0 if records and report["disassembled"] == len(records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
