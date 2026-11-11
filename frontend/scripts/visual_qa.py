"""Captura visual local del frontend con los servidores ya iniciados."""

import argparse
import sys
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / ".visual-qa-tools"))
from playwright.sync_api import sync_playwright  # noqa: E402


parser = argparse.ArgumentParser()
parser.add_argument("output", type=Path)
parser.add_argument("--width", type=int, default=1440)
parser.add_argument("--height", type=int, default=900)
parser.add_argument("--route", default="/")
args = parser.parse_args()
args.output.parent.mkdir(parents=True, exist_ok=True)

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(
        executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        headless=True,
    )
    page = browser.new_page(viewport={"width": args.width, "height": args.height}, device_scale_factor=1)
    errors: list[str] = []
    tile_responses: list[int] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("response", lambda response: tile_responses.append(response.status) if "tile.openstreetmap.org" in response.url else None)
    page.goto(f"http://127.0.0.1:5173{args.route}", wait_until="domcontentloaded")
    page.locator(".map-frame").wait_for(timeout=20000)
    if args.route in ("/", "/#overview"):
        page.get_by_text("559 registros observados").wait_for(timeout=20000)
    page.wait_for_load_state("networkidle", timeout=20000)
    try:
        minimum_tiles = 20 if args.width >= 1200 else 12
        page.wait_for_function("minimum => document.querySelectorAll('.leaflet-tile-loaded').length >= minimum || document.querySelector('.map-offline')", arg=minimum_tiles, timeout=15000)
    except Exception:
        pass
    page.screenshot(path=str(args.output), full_page=True)
    print(f"screenshot={args.output}")
    print(f"title={page.title()}")
    print(f"map_tiles={page.locator('.leaflet-tile-loaded').count()}")
    print(f"tile_responses={tile_responses}")
    print(f"tile_error_visible={page.locator('.map-offline').count() > 0}")
    print(f"page_errors={errors}")
    browser.close()
