"""Import R/Q/A matrices from a source Excel workbook without changing values."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import re
from typing import Any

from .candidates import Candidate, evaluate_candidate


def _normalise_sheet_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def _read_matrix_at(ws: Any, order: int, origin: tuple[int, int]) -> list[list[int]]:
    """Read an exact n×n block at a 1-based worksheet origin."""
    start_row, start_col = origin
    if start_row < 1 or start_col < 1:
        raise ValueError("Matrix origins are 1-based positive coordinates.")
    ws.reset_dimensions()
    block: list[list[int]] = []
    for row in ws.iter_rows(
        min_row=start_row,
        max_row=start_row + order - 1,
        min_col=start_col,
        max_col=start_col + order - 1,
        values_only=True,
    ):
        values = list(row)
        if len(values) != order or any(
            not isinstance(value, int) or isinstance(value, bool)
            for value in values
        ):
            raise ValueError(
                f"Worksheet {ws.title!r} does not contain an integer "
                f"{order}×{order} block at {origin}."
            )
        block.append(values)
    if len(block) != order:
        raise ValueError(
            f"Worksheet {ws.title!r} ended before the {order}×{order} block at {origin}."
        )
    return block


def _find_matrix_block(ws: Any, order: int) -> list[list[int]]:
    """Find a top-left integer block when no source-specific origin is supplied."""
    ws.reset_dimensions()
    first_rows = list(
        ws.iter_rows(
            min_row=1,
            max_row=min(12, order + 2),
            min_col=1,
            max_col=order + 3,
            values_only=True,
        )
    )
    candidates: list[tuple[int, int]] = []
    for row_index, row in enumerate(first_rows, start=1):
        for col_index in range(max(1, min(4, len(row) - order + 1))):
            values = row[col_index:col_index + order]
            if len(values) == order and all(
                isinstance(value, int) and not isinstance(value, bool)
                for value in values
            ):
                candidates.append((row_index, col_index + 1))

    errors = []
    for origin in candidates:
        try:
            return _read_matrix_at(ws, order, origin)
        except ValueError as exc:
            errors.append(str(exc))
    raise ValueError(
        f"Could not find a contiguous {order}×{order} integer matrix "
        f"near the top-left of worksheet {ws.title!r}."
    )


def _resolve_sheet(available: dict[str, str], key: str, order: int) -> str:
    names = {
        "R": [f"R{order}"],
        "Q": [f"Q{order}"],
        "A": [f"A{order}", f"A{order}Final", f"N{order}"],
    }[key]
    for name in names:
        actual = available.get(_normalise_sheet_name(name))
        if actual is not None:
            return actual
    raise ValueError(
        f"Missing worksheet for {key}{order}; available sheets: {list(available.values())}"
    )


def load_excel_candidate(
    path: str | Path,
    *,
    order: int,
    candidate_id: str | None = None,
    sheet_names: dict[str, str] | None = None,
    matrix_origins: dict[str, tuple[int, int]] | None = None,
) -> tuple[Candidate, object]:
    """Load source R/Q/A sheets, preserve values, and run the full audit.

    Sheet names default to R{n}, Q{n}, and A{n}; A{n}Final and N{n} are
    recognized for the final matrix. Supply sheet_names for other layouts.

    matrix_origins optionally maps R/Q/A to 1-based (row, column) coordinates.
    This is recommended for archival workbooks with numeric header rows or
    worksheets whose dimensions are not declared in the XLSX metadata.
    """
    try:
        from openpyxl import load_workbook
    except ImportError as exc:
        raise RuntimeError(
            "Excel import requires the optional dependency: pip install awfaqi[excel]"
        ) from exc

    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(source)
    if order < 1:
        raise ValueError("order must be a positive integer")

    workbook = load_workbook(source, read_only=True, data_only=True)
    try:
        available = {_normalise_sheet_name(name): name for name in workbook.sheetnames}
        resolved: dict[str, list[list[int]]] = {}
        for key in ("R", "Q", "A"):
            actual = (
                available.get(_normalise_sheet_name(sheet_names[key]))
                if sheet_names and key in sheet_names
                else _resolve_sheet(available, key, order)
            )
            if actual is None:
                raise ValueError(
                    f"Missing worksheet mapping for {key}; available sheets: {workbook.sheetnames}"
                )
            ws = workbook[actual]
            origin = matrix_origins.get(key) if matrix_origins else None
            resolved[key] = (
                _read_matrix_at(ws, order, origin)
                if origin is not None
                else _find_matrix_block(ws, order)
            )

        digest = sha256(source.read_bytes()).hexdigest()
        candidate = Candidate(
            candidate_id=candidate_id or f"excel-{order}x{order}-{digest[:12]}",
            order=order,
            r_matrix=resolved["R"],
            q_matrix=resolved["Q"],
            a_matrix=resolved["A"],
            source_kind="excel_import",
            source_file=source.name,
            source_sha256=digest,
            method="source_workbook_import",
        )
        report = evaluate_candidate(candidate)
        return candidate, report
    finally:
        workbook.close()
