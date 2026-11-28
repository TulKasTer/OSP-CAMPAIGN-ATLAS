"""Freeze the in-scope OSP Campaign Atlas dataset (V2.1) to data/dataset_v1_FROZEN.csv.

Creates base workspace directories if missing, validates V2.1 eligibility gates against
the Exclusion Log, exports a flattened CSV with pipe-delimited multi-value fields ready
for explode(), marks the output file read-only (0o444), and logs its SHA-256 digest.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import stat
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent

REQUIRED_DIRS = (
    "data",
    "analysis",
    "analysis/outputs",
    "figures",
    "templates",
    "writing",
    "log",
)

FROZEN_COLUMNS = [
    "campaign_id",
    "campaign_name",
    "publisher",
    "publisher_type",
    "publication_date",
    "case_source_type",
    "campaign_specificity",
    "attack_classification",
    "targeting_evidence",
    "outcome",
    "target",
    "channels",
    "channel_transition",
    "tactics",
    "role_attacker",
    "role_impersonated",
    "role_victim",
    "request",
    "pretext",
    "persuasion_principles",
    "timing",
    "impact",
    "information_website",
    "coding_date",
    "coder",
    "license",
    "note_on_ambiguity",
    "agreement_rate",
]

ALLOWED_CASE_SOURCE_TYPES = {
    "Standalone campaign report",
    "Illustrative case within aggregate report",
}

MULTI_VALUE_SEP = " | "


def ensure_directories() -> list[Path]:
    created: list[Path] = []
    for rel in REQUIRED_DIRS:
        path = REPO_ROOT / rel
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)
            created.append(path)
    return created


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def flatten_campaign_record(rec: dict[str, Any]) -> dict[str, str]:
    roles = rec.get("roles") or {}
    tactics = rec.get("tactics") or []
    persuasion = rec.get("persuasion_principles") or []

    return {
        "campaign_id": str(rec.get("campaign_id", "")).strip(),
        "campaign_name": str(rec.get("campaign_name", "")).strip(),
        "publisher": str(rec.get("publisher", "")).strip(),
        "publisher_type": str(rec.get("publisher_type", "")).strip(),
        "publication_date": str(rec.get("publication_date", "")).strip(),
        "case_source_type": str(rec.get("case_source_type", "")).strip(),
        "campaign_specificity": str(rec.get("campaign_specificity", "")).strip(),
        "attack_classification": str(rec.get("attack_classification", "")).strip(),
        "targeting_evidence": str(rec.get("targeting_evidence", "")).strip(),
        "outcome": str(rec.get("outcome", "")).strip(),
        "target": str(rec.get("target", "")).strip(),
        "channels": str(rec.get("channels", "")).strip(),
        "channel_transition": str(rec.get("channel_transition", "")).strip(),
        "tactics": MULTI_VALUE_SEP.join(str(x).strip() for x in tactics if str(x).strip()),
        "role_attacker": str(roles.get("role_attacker", "")).strip(),
        "role_impersonated": str(roles.get("role_impersonated", "")).strip(),
        "role_victim": str(roles.get("role_victim", "")).strip(),
        "request": str(rec.get("request", "")).strip(),
        "pretext": str(rec.get("pretext", "")).strip(),
        "persuasion_principles": MULTI_VALUE_SEP.join(
            str(x).strip() for x in persuasion if str(x).strip()
        ),
        "timing": str(rec.get("timing", "")).strip(),
        "impact": str(rec.get("impact", "")).strip(),
        "information_website": str(rec.get("information_website", "")).strip(),
        "coding_date": str(rec.get("coding_date", "")).strip(),
        "coder": str(rec.get("coder", "")).strip(),
        "license": str(rec.get("license", "")).strip(),
        "note_on_ambiguity": str(rec.get("note_on_ambiguity", "")).strip(),
        "agreement_rate": str(rec.get("agreement_rate", "")).strip(),
    }


def validate_in_scope(campaigns: list[dict[str, Any]], excluded: list[dict[str, Any]]) -> dict[str, Any]:
    excluded_ids = {str(e.get("excluded_id", "")).strip() for e in excluded}
    excluded_urls = {str(e.get("information_website", "")).strip() for e in excluded}

    seen_ids: set[str] = set()
    invalid_specificity: list[str] = []
    invalid_source_type: list[str] = []
    id_overlap: list[str] = []
    shared_source_urls: set[str] = set()

    for rec in campaigns:
        cid = str(rec.get("campaign_id", "")).strip()
        if not cid:
            raise ValueError("Found campaign record with empty campaign_id.")
        if cid in seen_ids:
            raise ValueError(f"Duplicate campaign_id detected: {cid}")
        seen_ids.add(cid)

        if cid in excluded_ids:
            id_overlap.append(cid)
        if str(rec.get("campaign_specificity", "")).strip() != "Single campaign":
            invalid_specificity.append(cid)
        if str(rec.get("case_source_type", "")).strip() not in ALLOWED_CASE_SOURCE_TYPES:
            invalid_source_type.append(cid)

        url = str(rec.get("information_website", "")).strip()
        if url and url in excluded_urls:
            shared_source_urls.add(url)

    if invalid_specificity or invalid_source_type or id_overlap:
        raise ValueError(
            "Out-of-scope records found: "
            f"specificity={invalid_specificity}, "
            f"case_source_type={invalid_source_type}, "
            f"excluded_overlap={id_overlap}"
        )

    return {
        "in_scope_campaigns": len(campaigns),
        "exclusion_log_records": len(excluded),
        "excluded_id_overlap": 0,
        "shared_aggregate_source_urls": len(shared_source_urls),
    }


def _portable_rel_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        return str(path)


def freeze_dataset(*, force: bool = False, frozen_csv_path: Path | None = None) -> dict[str, Any]:
    ensure_directories()

    campaigns_json = REPO_ROOT / "data" / "dataset" / "campaigns-dataset.json"
    exclusion_json = REPO_ROOT / "data" / "dataset" / "exclusion-log.json"
    env_frozen = os.getenv("ATLAS_FROZEN_CSV_PATH", "").strip()
    frozen_csv = frozen_csv_path or (Path(env_frozen) if env_frozen else REPO_ROOT / "data" / "dataset_v1_FROZEN.csv")

    with campaigns_json.open("r", encoding="utf-8") as fh:
        campaigns = json.load(fh)["campaigns"]
    with exclusion_json.open("r", encoding="utf-8") as fh:
        excluded = json.load(fh)["exclusion_log"]

    validation = validate_in_scope(campaigns, excluded)

    if frozen_csv.exists() and not force:
        digest = sha256_file(frozen_csv)
        is_readonly = not os.access(frozen_csv, os.W_OK)
        return {
            "status": "already_frozen",
            "path": _portable_rel_path(frozen_csv),
            "sha256": digest,
            "readonly": is_readonly,
            **validation,
        }

    if frozen_csv.exists() and force:
        os.chmod(frozen_csv, stat.S_IWRITE | stat.S_IREAD)

    frozen_csv.parent.mkdir(parents=True, exist_ok=True)
    with frozen_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FROZEN_COLUMNS, lineterminator="\n")
        writer.writeheader()
        for rec in campaigns:
            writer.writerow(flatten_campaign_record(rec))

    os.chmod(frozen_csv, stat.S_IREAD | stat.S_IRGRP | stat.S_IROTH)
    digest = sha256_file(frozen_csv)
    return {
        "status": "frozen_created",
        "path": _portable_rel_path(frozen_csv),
        "sha256": digest,
        "readonly": not os.access(frozen_csv, os.W_OK),
        **validation,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Freeze valid V2.1 campaigns into data/dataset_v1_FROZEN.csv")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-generate dataset_v1_FROZEN.csv even if it already exists.",
    )
    parser.add_argument(
        "--frozen-csv",
        type=Path,
        default=None,
        help="Optional custom output path for the frozen CSV snapshot.",
    )
    args = parser.parse_args()
    result = freeze_dataset(force=args.force, frozen_csv_path=args.frozen_csv)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
