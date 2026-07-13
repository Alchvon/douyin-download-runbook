"""Resolve and validate the configured download root without exposing secrets."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[1]
FILE_ATTRIBUTE_REPARSE_POINT = 0x400


def reject_reparse_components(path: Path) -> None:
    cursor = path
    while True:
        info = cursor.lstat()
        attributes = int(getattr(info, "st_file_attributes", 0))
        if cursor.is_symlink() or attributes & FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f"Output path contains a link/junction/reparse component: {cursor}")
        parent = cursor.parent
        if parent == cursor:
            break
        cursor = parent


def main() -> int:
    parser = argparse.ArgumentParser(description="Print the validated output path from a config")
    parser.add_argument("--config", required=True, type=Path)
    args = parser.parse_args()

    config_path = args.config.expanduser().resolve(strict=True)
    try:
        config_path.relative_to(PROJECT_ROOT)
    except ValueError as exc:
        raise ValueError("Config must stay inside the downloader project.") from exc

    data = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise ValueError("Config must contain a YAML mapping")
    raw_path = data.get("path")
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise ValueError("Config field 'path' must be a non-empty string")

    output = Path(raw_path).expanduser()
    if not output.is_absolute():
        output = PROJECT_ROOT / output
    lexical_output = Path(os.path.abspath(output))
    reject_reparse_components(lexical_output)

    resolved_output = lexical_output.resolve(strict=True)
    if not resolved_output.is_dir():
        raise NotADirectoryError(resolved_output)

    print(resolved_output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())