"""Remove plaintext Douyin cookies from local project files without printing values."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import yaml


def main() -> int:
    parser = argparse.ArgumentParser(description="Clear local Douyin cookie files")
    parser.add_argument("--config", required=True, type=Path)
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[1]
    config_path = args.config.expanduser().resolve(strict=True)
    try:
        config_path.relative_to(project_root)
    except ValueError as exc:
        raise ValueError("Config must stay inside the downloader project.") from exc

    data = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise ValueError("Config must contain a YAML mapping")
    data.pop("cookie", None)
    data["cookies"] = {}
    data["auto_cookie"] = False

    temp_path = config_path.with_name(config_path.name + ".tmp")
    try:
        temp_path.write_text(
            yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )
        os.replace(temp_path, config_path)
    finally:
        temp_path.unlink(missing_ok=True)

    removed = 0
    for path in (project_root / ".cookies.json", project_root / "config" / "cookies.json"):
        try:
            path.relative_to(project_root)
        except ValueError as exc:
            raise RuntimeError(f"Refusing path outside project: {path}") from exc
        if path.exists():
            path.unlink()
            removed += 1

    print(f"Local Douyin cookies cleared. Removed cookie files: {removed}.")
    print("This does not revoke an active server-side session; log out in Douyin if required.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())