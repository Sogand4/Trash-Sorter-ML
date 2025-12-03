#!/usr/bin/env python3
"""
Demo suite for Trash Sorter.

Runs all curated images against TRASH_API_URL and checks:

- tests/images_trash/                -> label contains "trash", flagged_low_conf == False
- tests/images_recycle/              -> label contains "recycle", flagged_low_conf == False
- tests/images_compost/              -> label contains "compost", flagged_low_conf == False
- tests/images_low_confidence/       -> flagged_low_conf == True (any label)
- tests/images_too_large_error/      -> request is rejected safely (non-200 or error field)

Usage (from repo root, after setting TRASH_API_URL in .env or env var):
    py -3 scripts/demo_suite.py
or  python3 scripts/demo_suite.py
"""

import base64
import json
import os
import sys
from pathlib import Path
from typing import Dict, Any, Tuple, List

import requests

def load_dotenv_from_repo_root() -> None:
    """Minimal .env loader for repo root (no extra dependencies)."""
    repo_root = Path(__file__).resolve().parents[1]
    dotenv_path = repo_root / ".env"
    if not dotenv_path.exists():
        return

    try:
        for line in dotenv_path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            # Don't overwrite if already set in real env
            if key and key not in os.environ:
                os.environ[key] = value
    except Exception as e:
        sys.stderr.write(f"WARNING: failed to load .env: {e}\n")

def get_api_url() -> str:
    api_url = os.getenv("TRASH_API_URL")
    if not api_url:
        sys.stderr.write(
            "ERROR: TRASH_API_URL is not set.\n"
            "Set it in .env or export TRASH_API_URL before running the demo suite.\n"
        )
        sys.exit(1)
    return api_url


def iter_images_in_dir(path: Path) -> List[Path]:
    if not path.exists():
        return []
    return [p for p in sorted(path.iterdir()) if p.is_file()]


def send_image_base64(api_url: str, image_path: Path) -> Tuple[int, Dict[str, Any]]:
    """Send image as JSON {image_base64: ...} to match lambda_handler."""
    img_bytes = image_path.read_bytes()
    img_b64 = base64.b64encode(img_bytes).decode("utf-8")

    payload = {"image_base64": img_b64}
    resp = requests.post(api_url, json=payload, timeout=20)

    try:
        data = resp.json()
    except Exception:
        data = {}
    return resp.status_code, data


def label_contains(expected: str, label: str) -> bool:
    return expected.lower() in label.lower()


def is_low_conf_flag_true(data: Dict[str, Any]) -> bool:
    val = data.get("flagged_low_conf")
    return isinstance(val, bool) and val


def run_category(
    name: str,
    directory: Path,
    api_url: str,
    expected_label_substring: str = None,
    expect_low_conf: bool = False,
    expect_error: bool = False,
) -> Tuple[int, int]:
    print(f"\n==> Category: {name} ({directory})")
    images = iter_images_in_dir(directory)
    if not images:
        print("  (no images found, skipping)")
        return 0, 0

    passed = 0
    total = 0

    for img in images:
        total += 1
        status, data = send_image_base64(api_url, img)
        label = str(data.get("label", ""))

        print(f"  [{img.name}] status={status}, label={label!r}, keys={list(data.keys())}")

        if expect_error:
            # Any non-200 OR an explicit error field counts as safe failure
            if status != 200 or "error" in data:
                passed += 1
            else:
                print("    FAIL: expected error or non-200 for failing_large_image")
            continue

        # For non-error categories:
        if status != 200:
            print(f"    FAIL: expected 200 OK, got {status}")
            continue

        if expected_label_substring:
            if not label:
                print("    FAIL: no label field in response")
                continue
            if not label_contains(expected_label_substring, label):
                print(
                    f"    FAIL: label {label!r} does not contain "
                    f"{expected_label_substring!r}"
                )
                continue

        if expect_low_conf:
            if not is_low_conf_flag_true(data):
                print("    FAIL: expected flagged_low_conf == True")
                continue
        else:
            if is_low_conf_flag_true(data):
                print("    FAIL: did not expect flagged_low_conf for this category")
                continue

        passed += 1

    print(f"  Summary for {name}: {passed}/{total} images passed")
    return passed, total


def main() -> int:
    load_dotenv_from_repo_root()
    repo_root = Path(__file__).resolve().parents[1]
    api_url = get_api_url()

    categories = [
        {
            "name": "trash",
            "dir": repo_root / "tests" / "images_trash",
            "expected_label_substring": "trash",
            "expect_low_conf": False,
            "expect_error": False,
        },
        {
            "name": "recycle",
            "dir": repo_root / "tests" / "images_recycle",
            "expected_label_substring": "recycle",
            "expect_low_conf": False,
            "expect_error": False,
        },
        {
            "name": "compost",
            "dir": repo_root / "tests" / "images_compost",
            "expected_label_substring": "compost",
            "expect_low_conf": False,
            "expect_error": False,
        },
        {
            "name": "low_confidence",
            "dir": repo_root / "tests" / "images_low_confidence",
            "expected_label_substring": None,  # any label okay
            "expect_low_conf": True,
            "expect_error": False,
        },
        {
            "name": "failing_large_image",
            "dir": repo_root / "tests" / "images_too_large_error",
            "expected_label_substring": None,
            "expect_low_conf": False,
            "expect_error": True,
        },
    ]

    print(f"Using TRASH_API_URL = {api_url}\n")

    grand_pass = 0
    grand_total = 0

    for cfg in categories:
        p, t = run_category(
            name=cfg["name"],
            directory=cfg["dir"],
            api_url=api_url,
            expected_label_substring=cfg["expected_label_substring"],
            expect_low_conf=cfg["expect_low_conf"],
            expect_error=cfg["expect_error"],
        )
        grand_pass += p
        grand_total += t

    print("\n=== Demo suite summary ===")
    print(f"Total: {grand_pass}/{grand_total} images passed")

    if grand_total == 0:
        print("WARNING: no demo images found. Check tests/images_* structure.")
        return 1

    return 0 if grand_pass == grand_total else 1


if __name__ == "__main__":
    raise SystemExit(main())
