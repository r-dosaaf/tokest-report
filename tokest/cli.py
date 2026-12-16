"""Command line entry point for the token estimate reporter."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Sequence, Tuple

from . import estimator, store

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv"}
TEXT_SUFFIXES = {
    ".py", ".md", ".toml", ".txt", ".json", ".csv",
    ".sh", ".cfg", ".ini", ".yaml", ".yml",
}


def collect_files(root: Path) -> List[Path]:
    """List scannable text files under root, sorted and filtered."""
    if root.is_file():
        return [root]
    found: List[Path] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        found.append(path)
    return found


def estimate_tree(root: Path, model: str) -> List[Tuple[str, int]]:
    """Estimate every scannable file under root with the named model."""
    fn = estimator.get_heuristic(model)
    rows: List[Tuple[str, int]] = []
    for path in collect_files(root):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rows.append((str(path), fn(text)))
    return rows


def build_report(root: Path, model: str, rows: Sequence[Tuple[str, int]]) -> dict:
    """Assemble the JSON-ready report for one run."""
    return {
        "root": str(root),
        "model": model,
        "files": [{"path": path, "tokens": tokens} for path, tokens in rows],
        "total": sum(tokens for _, tokens in rows),
    }


def format_table(rows: Sequence[Tuple[str, int]]) -> str:
    """Render rows as an aligned two-column table."""
    width = max((len(path) for path, _ in rows), default=4)
    lines = [f"{'file'.ljust(width)}  tokens"]
    for path, tokens in rows:
        lines.append(f"{path.ljust(width)}  {tokens}")
    return "\n".join(lines)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="tokest", description="Estimate token counts per file."
    )
    parser.add_argument("path", nargs="?", default=".", help="file or directory to scan")
    parser.add_argument("--model", default="heuristic-v1", help="heuristic name")
    parser.add_argument("--db", default=None, help="sqlite file for run history")
    parser.add_argument("--json", action="store_true", help="emit JSON instead of a table")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    root = Path(args.path)
    if not root.exists():
        print(f"path not found: {root}", file=sys.stderr)
        return 2
    try:
        rows = estimate_tree(root, args.model)
    except KeyError as exc:
        print(exc.args[0], file=sys.stderr)
        return 2
    report = build_report(root, args.model, rows)
    if args.db:
        conn = store.connect(Path(args.db))
        store.record_run(conn, args.model, root, rows)
        conn.close()
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(format_table(rows))
        print(f"total: {report['total']} tokens ({args.model})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
