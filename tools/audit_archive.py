"""Audit every workbook in the AWFAQI approved-matrices ZIP archive.

Usage:
    pip install -e ".[excel]"
    python tools/audit_archive.py "Approved Matrices.zip" --output audit-output
"""

from __future__ import annotations

import argparse
import json
import re
import zipfile
from pathlib import Path

import openpyxl

from awfaqi import audit_matrices


ORDERS = [4, 5, 6, 7, 8, 9, 10, 18, 20, 30, 40, 50, 60, 70, 80, 90,
          100, 200, 300, 400, 500, 600, 700, 800, 900, 1000]


def sheet_names(n: int) -> tuple[str, str, str]:
    final = f"A{n}"
    if n <= 10:
        final = f"A{n}_Final"
    elif n in (30, 40, 50, 60, 80):
        final = f"N{n}"
    elif n == 900:
        final = "A900_Final"
    elif n == 1000:
        final = "A1000_Final"
    return f"R{n}", f"Q{n}", final


def read_matrix(ws, n: int) -> list[list[int]]:
    rows: list[list[int]] = []
    for row in ws.iter_rows(values_only=True):
        values = list(row)
        first = values[0] if values else None
        if isinstance(first, str):
            if re.fullmatch(r"(?:صف\s*\d+|R\d+)", first.strip()):
                numeric = [int(v) for v in values[1:]
                           if isinstance(v, (int, float)) and float(v).is_integer()]
                if len(numeric) >= n:
                    rows.append(numeric[-n:])
            continue
        numeric = [int(v) for v in values
                   if isinstance(v, (int, float)) and float(v).is_integer()]
        if len(numeric) >= n:
            rows.append(numeric[-n:])

    if len(rows) > n:
        rows = rows[-n:]
    if len(rows) != n or any(len(row) != n for row in rows):
        raise ValueError(f"{ws.title}: extracted {len(rows)} rows; expected {n}x{n}")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, default=Path("audit-output"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    results = []
    with zipfile.ZipFile(args.archive) as archive:
        names = set(archive.namelist())
        for n in ORDERS:
            filename = f"Approved Matrices/{n}x{n}.xlsx"
            if filename not in names:
                raise FileNotFoundError(filename)
            with archive.open(filename) as stream:
                workbook = openpyxl.load_workbook(stream, read_only=True, data_only=True)
                try:
                    r_name, q_name, a_name = sheet_names(n)
                    r = read_matrix(workbook[r_name], n)
                    q = read_matrix(workbook[q_name], n)
                    a = read_matrix(workbook[a_name], n)
                    report = audit_matrices(r, q, a)
                    item = {
                        "order": n,
                        "passed": report.passed,
                        "checks": report.checks,
                        "errors": report.errors,
                        "constants": {
                            "source_line_sum": n * (n + 1) // 2,
                            "magic_constant": n * (n * n + 1) // 2,
                        },
                    }
                finally:
                    workbook.close()
            (args.output / f"n{n}.json").write_text(
                json.dumps(item, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            results.append(item)
            print(f"{n}x{n}: {'PASS' if item['passed'] else 'FAIL'}")

    summary = {
        "workbooks": len(results),
        "passed": sum(item["passed"] for item in results),
        "failed": sum(not item["passed"] for item in results),
        "orders": results,
    }
    (args.output / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    if summary["failed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
