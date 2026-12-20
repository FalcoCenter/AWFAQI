from hashlib import sha256

import pytest

openpyxl = pytest.importorskip("openpyxl")
from openpyxl import Workbook

from awfaqi.ingest import load_excel_candidate


def test_import_preserves_source_matrices_and_records_workbook_hash(tmp_path):
    path = tmp_path / "sample.xlsx"
    workbook = Workbook()
    workbook.remove(workbook.active)

    matrices = {
        "R4": [[1, 2, 3, 4], [3, 4, 1, 2], [2, 1, 4, 3], [4, 3, 2, 1]],
        "Q4": [[1, 2, 3, 4], [2, 1, 4, 3], [3, 4, 1, 2], [4, 3, 2, 1]],
        "A4": [[1, 6, 11, 16], [10, 13, 4, 7], [7, 4, 13, 10], [16, 11, 6, 1]],
    }
    for name, matrix in matrices.items():
        ws = workbook.create_sheet(name)
        ws.append([f"{name} source matrix"])
        for row in matrix:
            ws.append(row)
    workbook.save(path)

    candidate, report = load_excel_candidate(path, order=4)

    assert candidate.r_matrix == matrices["R4"]
    assert candidate.q_matrix == matrices["Q4"]
    assert candidate.a_matrix == matrices["A4"]
    assert candidate.source_sha256 == sha256(path.read_bytes()).hexdigest()
    assert candidate.source_file == "sample.xlsx"
    assert candidate.status == ("audited_pass" if report.passed else "audited_fail")


def test_import_rejects_missing_matrix_sheet(tmp_path):
    path = tmp_path / "missing.xlsx"
    workbook = Workbook()
    workbook.active.title = "R4"
    workbook.save(path)

    with pytest.raises(ValueError, match="Missing worksheet"):
        load_excel_candidate(path, order=4)


def test_import_supports_n_sheet_and_explicit_matrix_origins(tmp_path):
    path = tmp_path / "archive_style.xlsx"
    workbook = Workbook()
    workbook.remove(workbook.active)
    matrices = {
        "R4": [[1, 2, 3, 4], [3, 4, 1, 2], [2, 1, 4, 3], [4, 3, 2, 1]],
        "Q4": [[1, 2, 3, 4], [2, 1, 4, 3], [3, 4, 1, 2], [4, 3, 2, 1]],
        "N4": [[1, 6, 11, 16], [10, 13, 4, 7], [7, 4, 13, 10], [16, 11, 6, 1]],
    }
    for name, matrix in matrices.items():
        ws = workbook.create_sheet(name)
        ws.append([f"{name} title"])
        ws.append(["index", 1, 2, 3, 4])
        for index, row in enumerate(matrix, start=1):
            ws.append([index, *row])
    workbook.save(path)

    candidate, report = load_excel_candidate(
        path,
        order=4,
        matrix_origins={"R": (3, 2), "Q": (3, 2), "A": (3, 2)},
    )
    assert candidate.r_matrix == matrices["R4"]
    assert candidate.q_matrix == matrices["Q4"]
    assert candidate.a_matrix == matrices["N4"]
    assert report.checks["A_formula"] is True
