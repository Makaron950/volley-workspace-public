#!/usr/bin/env python3
"""Compare two VSM versions of the same match and derive reception corrections."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from extract_receptions import write_manifest, extract_vsm_receptions


SCOUT_CORRECTED_COLUMNS = [
    "match_id",
    "set_no",
    "rally_no",
    "reception_id",
    "team",
    "player",
    "start_ms",
    "end_ms",
    "final_effect",
    "score_home",
    "score_away",
    "rotation",
    "was_corrected",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Porownaj surowa i poprawiona wersje VSM tego samego meczu, "
            "zbuduj scout_corrected.csv i opcjonalnie zaktualizuj receptions.parquet."
        )
    )
    parser.add_argument("--raw-vsm", required=True, help="Wersja meczu przed korekta.")
    parser.add_argument("--corrected-vsm", required=True, help="Wersja meczu po korekcie.")
    parser.add_argument("--output-csv", required=True, help="Docelowy scout_corrected.csv.")
    parser.add_argument(
        "--match-id",
        help="Wymusza wspolny match_id. Domyslnie bierze z nazwy raw-vsm.",
    )
    parser.add_argument(
        "--manifest-parquet",
        help="Opcjonalny receptions.parquet do aktualizacji albo utworzenia.",
    )
    parser.add_argument(
        "--report-json",
        help="Opcjonalny plik JSON z raportem zmian i mismatchy.",
    )
    parser.add_argument(
        "--allow-mismatch",
        action="store_true",
        help="Nie przerywaj, jesli liczba albo klucze przyjec nie sa identyczne.",
    )
    return parser.parse_args()


def enumerate_rows(rows: list[dict[str, Any]]) -> list[tuple[tuple[Any, ...], dict[str, Any]]]:
    seen: dict[tuple[Any, ...], int] = {}
    enumerated: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
    for row in rows:
        base_key = (
            row["set_no"],
            row["rally_no"],
            row["team"],
        )
        occurrence = seen.get(base_key, 0) + 1
        seen[base_key] = occurrence
        full_key = base_key + (occurrence,)
        enumerated.append((full_key, row))
    return enumerated


def build_corrected_rows(
    raw_rows: list[dict[str, Any]],
    corrected_rows: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    raw_pairs = enumerate_rows(raw_rows)
    corrected_pairs = enumerate_rows(corrected_rows)

    raw_map = dict(raw_pairs)
    corrected_map = dict(corrected_pairs)
    raw_keys = set(raw_map)
    corrected_keys = set(corrected_map)

    missing_in_corrected = sorted(raw_keys - corrected_keys)
    extra_in_corrected = sorted(corrected_keys - raw_keys)
    shared_keys = [key for key, _ in raw_pairs if key in corrected_map]

    output_rows: list[dict[str, Any]] = []
    changed = 0

    for key in shared_keys:
        raw_row = raw_map[key]
        corrected_row = corrected_map[key]
        final_effect = corrected_row["current_effect"]
        was_corrected = final_effect != raw_row["current_effect"]
        if was_corrected:
            changed += 1

        output_rows.append(
            {
                "match_id": raw_row["match_id"],
                "set_no": raw_row["set_no"],
                "rally_no": raw_row["rally_no"],
                "reception_id": raw_row["reception_id"],
                "team": raw_row["team"],
                "player": raw_row["player"],
                "start_ms": raw_row["start_ms"],
                "end_ms": raw_row["end_ms"],
                "final_effect": final_effect,
                "score_home": raw_row["score_home"],
                "score_away": raw_row["score_away"],
                "rotation": raw_row["rotation"],
                "was_corrected": was_corrected,
            }
        )

    report = {
        "raw_receptions": len(raw_rows),
        "corrected_receptions": len(corrected_rows),
        "matched_receptions": len(output_rows),
        "changed_receptions": changed,
        "missing_in_corrected": [list(item) for item in missing_in_corrected[:25]],
        "extra_in_corrected": [list(item) for item in extra_in_corrected[:25]],
        "missing_in_corrected_count": len(missing_in_corrected),
        "extra_in_corrected_count": len(extra_in_corrected),
    }
    return output_rows, report


def write_corrected_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=SCOUT_CORRECTED_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def update_manifest(
    manifest_path: Path,
    raw_rows: list[dict[str, Any]],
    corrected_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    try:
        import pandas as pd
    except ImportError as exc:
        raise RuntimeError("Do aktualizacji parquet potrzebny jest pandas.") from exc

    correction_index = {
        (row["match_id"], row["set_no"], row["rally_no"], row["team"]): row
        for row in corrected_rows
    }

    if manifest_path.exists():
        df = pd.read_parquet(manifest_path)
    else:
        seed_rows = []
        for row in raw_rows:
            key = (row["match_id"], row["set_no"], row["rally_no"], row["team"])
            correction_row = correction_index.get(key)
            seed_rows.append(
                {
                    "match_id": row["match_id"],
                    "set_no": row["set_no"],
                    "rally_no": row["rally_no"],
                    "reception_id": row["reception_id"],
                    "video_path": "",
                    "start_ms": row["start_ms"],
                    "end_ms": row["end_ms"],
                    "receiver_team": row["team"],
                    "receiver_player": row["player"],
                    "current_effect": row["current_effect"],
                    "final_effect": correction_row["final_effect"] if correction_row else None,
                    "was_corrected": correction_row["was_corrected"] if correction_row else None,
                    "score_home": row["score_home"],
                    "score_away": row["score_away"],
                    "rotation": row["rotation"],
                    "quality_flag": None,
                }
            )
        write_manifest(manifest_path, seed_rows, append=False)
        return {"manifest_mode": "created", "rows_written": len(seed_rows)}

    updated = 0
    index_lookup = {}
    for index, record in df.iterrows():
        key = (
            record["match_id"],
            record["set_no"],
            record["rally_no"],
            record["receiver_team"],
        )
        index_lookup[key] = index

    for row in corrected_rows:
        key = (row["match_id"], row["set_no"], row["rally_no"], row["team"])
        index = index_lookup.get(key)
        if index is None:
            continue
        df.at[index, "final_effect"] = row["final_effect"]
        df.at[index, "was_corrected"] = row["was_corrected"]
        updated += 1

    df.to_parquet(manifest_path, index=False)
    return {"manifest_mode": "updated", "rows_updated": updated}


def main() -> int:
    args = parse_args()
    raw_vsm = Path(args.raw_vsm)
    corrected_vsm = Path(args.corrected_vsm)
    output_csv = Path(args.output_csv)

    for path in (raw_vsm, corrected_vsm):
        if not path.exists():
            print(f"Brak pliku: {path}", file=sys.stderr)
            return 1

    match_id = args.match_id or raw_vsm.stem
    raw_rows, _, _ = extract_vsm_receptions(raw_vsm, SimpleNamespace(match_id=match_id))
    corrected_base_rows, _, _ = extract_vsm_receptions(
        corrected_vsm, SimpleNamespace(match_id=match_id)
    )

    merged_rows, report = build_corrected_rows(raw_rows, corrected_base_rows)

    if not args.allow_mismatch and (
        report["missing_in_corrected_count"] or report["extra_in_corrected_count"]
    ):
        print(json.dumps(report, ensure_ascii=True, indent=2), file=sys.stderr)
        print("Klucze przyjec nie zgadzaja sie miedzy raw i corrected VSM.", file=sys.stderr)
        return 1

    write_corrected_csv(output_csv, merged_rows)

    if args.manifest_parquet:
        manifest_report = update_manifest(Path(args.manifest_parquet), raw_rows, merged_rows)
        report.update(manifest_report)
        report["manifest_parquet"] = args.manifest_parquet

    report["output_csv"] = str(output_csv)

    if args.report_json:
        report_path = Path(args.report_json)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=True, indent=2), encoding="utf-8")
        report["report_json"] = str(report_path)

    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
