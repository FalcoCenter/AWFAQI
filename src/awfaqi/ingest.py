"""Import R/Q/A matrices from a source Excel workbook without changing values."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import re

from .candidates import Candidate, evaluate_candidate


def _normalise_sheet_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def _find_matrix_block(ws, order: int) -> list[list[int]]:
    """Find an order×order integer block near the worksheet's top-left corner."""
    max_start_row = min(10, max(1, ws.max_row - order + 1))
    max_start_col = min(10, max(1, ws.max_column - order + 1))

    for start_row in range(1, max_start_row + 1):
        for start_col in range(1, max_start_col + 1):
            rows = ws.iter_rows(
                min_row=start_row,
                max_row=start_row + order - 1,
                min_col=start_col,
                max_col=start_col + order - 1,
                values_only=True,
            )
            block = [list(row) for row in rows]
            if len(block) != order or any(len(row) != order for row in block):
                continue
            if all(
                isinstance(value, int) and not isinstance(value, bool)
                for row in block
                for value in row
            ):
                return block
    raise ValueError(
        f"Could not find a contiguous {order}×{order} integer matrix "
        f"near the top-left of worksheet {ws.title!r}."
    )


def load_excel_candidate(
    path: str | Path,
    *,
    order: int,
    candidate_id: str | None = None,
    sheet_names: dict[str, str] | None = None,
) -> tuple[Candidate, object]:
    """Load named R/Q/A sheets, preserve their values, and run the full audit.

    Expected sheet names are R{n}/Q{n}/A{n} or R/Q/A. A custom mapping
    such as {"R": "Rank Matrix", "Q": "Position Matrix", "A": "Final"} may
    be supplied for workbooks with different naming conventions.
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
        mapping = sheet_names or {
            "R": f"R{order}",
            "Q": f"Q{order}",
            "A": f"A{order}",
        }
        resolved = {}
        for key in ("R", "Q", "A"):
            requested = mapping.get(key, key)
            actual = available.get(_normalise_sheet_name(requested))
            if actual is None and sheet_names is None:
                actual = available.get(_normalise_sheet_name(key))
            if actual is None:
                raise ValueError(
                    f"Missing worksheet for {key}; available sheets: {workbook.sheetnames}"
                )
            resolved[key] = _find_matrix_block(workbook[actual], order)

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
