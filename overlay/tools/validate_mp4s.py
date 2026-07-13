"""Validate every MP4 below a download root without modifying files."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path
from typing import Any

import imageio_ffmpeg


def deep_decode(path: Path) -> tuple[bool, str | None]:
    command = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-hide_banner",
        "-loglevel",
        "error",
        "-xerror",
        "-nostdin",
        "-i",
        str(path),
        "-map",
        "0:v?",
        "-map",
        "0:a?",
        "-f",
        "null",
        os.devnull,
    ]
    completed = subprocess.run(
        command,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if completed.returncode == 0:
        return True, None
    detail = (completed.stderr or "ffmpeg returned a non-zero status").strip()
    return False, detail[-2000:]


def inspect_mp4(path: Path, *, deep: bool) -> dict[str, Any]:
    result: dict[str, Any] = {
        "path": str(path),
        "bytes": path.stat().st_size,
        "valid": False,
    }
    if result["bytes"] <= 0:
        result["error"] = "empty file"
        return result

    with path.open("rb") as stream:
        header = stream.read(12)
    if len(header) < 8 or header[4:8] != b"ftyp":
        result["error"] = "missing MP4 ftyp signature"
        return result

    reader = None
    try:
        reader = imageio_ffmpeg.read_frames(str(path), pix_fmt="rgb24")
        metadata = next(reader)
        duration = float(metadata.get("duration") or 0)
        size = metadata.get("size")
        if duration <= 0:
            raise ValueError("duration is not positive")
        if not isinstance(size, (list, tuple)) or len(size) != 2 or min(size) <= 0:
            raise ValueError("invalid frame size")
        result.update(
            {
                "valid": True,
                "duration": duration,
                "fps": metadata.get("fps"),
                "width": int(size[0]),
                "height": int(size[1]),
            }
        )
    except Exception as exc:  # noqa: BLE001 - report each failed file
        result["error"] = str(exc)
    finally:
        if reader is not None:
            reader.close()

    if result["valid"] and deep:
        decoded, error = deep_decode(path)
        result["deep_decoded"] = decoded
        if not decoded:
            result["valid"] = False
            result["error"] = error
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate all MP4 files below a directory")
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument(
        "--deep",
        action="store_true",
        help="Decode all video/audio frames with ffmpeg; slower but detects mid-file corruption",
    )
    args = parser.parse_args()

    root = args.root.expanduser().resolve(strict=True)
    if not root.is_dir():
        raise NotADirectoryError(root)

    files = sorted(
        path for path in root.rglob("*") if path.is_file() and path.suffix.lower() == ".mp4"
    )
    if not files:
        print(json.dumps({"root": str(root), "error": "no MP4 files found"}, ensure_ascii=False))
        return 2

    results = [inspect_mp4(path, deep=args.deep) for path in files]
    summary = {
        "root": str(root),
        "validation_mode": "deep_decode" if args.deep else "quick_metadata",
        "mp4_count": len(results),
        "valid_count": sum(1 for item in results if item["valid"]),
        "invalid_count": sum(1 for item in results if not item["valid"]),
        "total_bytes": sum(int(item["bytes"]) for item in results),
        "files": results,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["invalid_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())