"""Capture Douyin cookies with locally installed Microsoft Edge.

Credentials are entered by the user in Edge. Cookie values are written only to
the selected project config and .cookies.json; values are never printed.

Adapted from jiji262/douyin-downloader tools/cookie_fetcher.py at commit
bfd3caece067c789579590471e5316e25bd1c5b3 under the MIT License.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from playwright.async_api import async_playwright

from tools import cookie_fetcher as base
from utils.cookie_utils import sanitize_cookies


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT = PROJECT_ROOT / ".cookies.json"


def find_edge() -> Path:
    candidates = [
        Path(os.environ.get("PROGRAMFILES(X86)", "")) / "Microsoft/Edge/Application/msedge.exe",
        Path(os.environ.get("PROGRAMFILES", "")) / "Microsoft/Edge/Application/msedge.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Edge/Application/msedge.exe",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("Microsoft Edge was not found in Program Files.")


async def capture(config_path: Path) -> int:
    edge = find_edge()
    observed_cookie_headers: list[str] = []
    observed_mstokens: list[str] = []

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(
            headless=False,
            executable_path=str(edge),
        )
        context = await browser.new_context()
        page = await context.new_page()

        def on_request(request: Any) -> None:
            try:
                headers = request.headers or {}
                if headers.get("cookie"):
                    observed_cookie_headers.append(headers["cookie"])
                url = request.url or ""
                query = parse_qs(urlparse(url).query)
                if query.get("msToken"):
                    observed_mstokens.append((query["msToken"][0] or "").strip())
                token = base.extract_ms_token_from_text(url)
                if token:
                    observed_mstokens.append(token)
            except Exception:
                return

        page.on("request", on_request)
        print("[INFO] Sign in to Douyin in the Edge window that just opened.")
        print("[INFO] When the homepage shows your account, return here and press Enter.")
        await base.wait_for_login_confirmation(page, base.DEFAULT_URL)

        storage = await context.storage_state()
        cookies = sanitize_cookies(
            {
                item["name"]: item["value"]
                for item in storage["cookies"]
                if item["domain"].endswith("douyin.com")
            }
        )
        ms_token = await base.try_extract_ms_token(
            page,
            cookies,
            observed_cookie_headers,
            observed_mstokens,
        )
        if ms_token and not cookies.get("msToken"):
            cookies["msToken"] = ms_token

        await context.close()
        await browser.close()

    picked = sanitize_cookies(base.filter_cookies(cookies))
    OUTPUT.write_text(json.dumps(picked, ensure_ascii=False, indent=2), encoding="utf-8")
    base.update_config(config_path, picked)

    missing = base.REQUIRED_KEYS - picked.keys()
    print(f"[INFO] Saved {len(picked)} cookie keys locally; values were not printed.")
    if missing:
        print(f"[WARN] Missing required keys: {', '.join(sorted(missing))}")
        print("[WARN] If download metadata fails, repeat login and wait longer before pressing Enter.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture Douyin cookies with Microsoft Edge")
    parser.add_argument(
        "--config",
        type=Path,
        default=PROJECT_ROOT / "trial-task.yml",
        help="Project YAML config to update",
    )
    args = parser.parse_args()

    config_path = args.config.expanduser().resolve(strict=True)
    try:
        config_path.relative_to(PROJECT_ROOT)
    except ValueError as exc:
        raise ValueError("Config must stay inside the downloader project.") from exc
    return asyncio.run(capture(config_path))


if __name__ == "__main__":
    raise SystemExit(main())