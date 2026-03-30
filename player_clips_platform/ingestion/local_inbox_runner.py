from __future__ import annotations

import argparse
import json

from .discovery import discover_local_inbox


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Scan a local inbox folder and detect session directories ready for processing."
    )
    parser.add_argument("--inbox", required=True, help="Root inbox directory containing session subfolders.")
    parser.add_argument("--out", required=True, help="Output root used to derive per-session output directories.")
    parser.add_argument("--source-type", choices=["training", "match"], default="training")
    parser.add_argument("--team", help="Optional team filter to carry into the inferred assets.")
    return parser


def main() -> int:
    args = _build_parser().parse_args()
    candidates = discover_local_inbox(
        inbox_dir=args.inbox,
        output_root=args.out,
        source_type=args.source_type,
        team_filter=args.team,
    )
    print(json.dumps([candidate.to_dict() for candidate in candidates], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
