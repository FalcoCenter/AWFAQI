"""Extract and independently audit all matrices from Approved Matrices.zip.

Run from the repository root:
    python tools/import_archive.py /path/to/Approved\ Matrices.zip

The command writes one JSON matrix payload per rank under data/matrices/.
It never repairs source values and aborts before publishing outputs if any source
hash or mathematical audit fails.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import zipfile

from awfaqi import load_excel_candidate


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "source_workbooks.json"
ARCHIVE_SHA256 = "3d97a069d9f166d4f5b7657b89bb05f59640353321c17c51ba720f882dbf2708"


def digest_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data" / "matrices")
    args = parser.parse_args()

    archive = args.archive.resolve()
    if not archive.is_file():
        parser.error(f"Archive not found: {archive}")
    archive_hash = digest_file(archive)
    if archive_hash != ARCHIVE_SHA256:
        parser.error(
            "Archive SHA-256 does not match the approved source manifest; "
            "no matrix files were written."
        )

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    staged: list[tuple[Path, Path]] = []

    with tempfile.TemporaryDirectory(prefix="awfaqi-import-") as temporary:
        temp_root = Path(temporary)
        with zipfile.ZipFile(archive) as source_zip:
            for item in manifest["workbooks"]:
                order = item["order"]
                member = f"Approved Matrices/{item['file']}"
                extracted = temp_root / item["file"]
                extracted.write_bytes(source_zip.read(member))

                actual_hash = digest_file(extracted)
                if actual_hash != item["sha256"]:
                    raise ValueError(
                        f"Source workbook hash mismatch for {item['file']}; "
                        "no matrix files were published."
                    )

                candidate, report = load_excel_candidate(
                    extracted,
                    order=order,
                    candidate_id=f"archive-{order}x{order}",
                    sheet_names=item["sheets"],
                    matrix_origins={
                        key: tuple(item["matrix_origin_1based"])
                        for key in ("R", "Q", "A")
                    },
                )
                if not report.passed or candidate.status != "audited_pass":
                    raise ValueError(
                        f"{order}×{order} failed audit: {report.errors}"
                    )

                payload = {
                    "schema_version": 1,
                    "order": order,
                    "source_file": item["file"],
                    "source_workbook_sha256": actual_hash,
                    "source_archive_sha256": archive_hash,
                    "source_sheets": item["sheets"],
                    "matrix_origin_1based": item["matrix_origin_1based"],
                    "audit": {
                        "checks_total": len(report.checks),
                        "passed": sum(report.checks.values()),
                        "failed": len(report.checks) - sum(report.checks.values()),
                        "checks": report.checks,
                    },
                    "R": candidate.r_matrix,
                    "Q": candidate.q_matrix,
                    "A": candidate.a_matrix,
                }
                staged_file = temp_root / f"n{order}.json"
                staged_file.write_text(
                    json.dumps(payload, separators=(",", ":")) + "\n",
                    encoding="utf-8",
                )
                staged.append((staged_file, output_dir / f"n{order}.json"))
                print(f"{order}×{order}: {len(report.checks)}/{len(report.checks)} PASS")

    # Publish only after every workbook has passed.
    for staged_file, destination in staged:
        destination.write_bytes(staged_file.read_bytes())

    print(f"Imported {len(staged)} verified matrix sets into {output_dir}")
    print("These files are repository source payloads; approval remains a separate step.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
