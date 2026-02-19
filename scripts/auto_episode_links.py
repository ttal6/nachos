#!/usr/bin/env python3
"""Semi-automatic pipeline for collecting episode links behind Cloudflare.

Manual effort is intentionally tiny:
1) Open browser profile once.
2) Solve Cloudflare / login if needed.
3) Press Enter in terminal.

Everything else (link extraction + cookie export) is automatic.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright


DEFAULT_SELECTORS = [
    "a[href*='episode']",
    "a[href*='ep']",
    "a[href*='watch']",
    "a[href*='פרק']",
    "a[href*='פרקים']",
    ".episodes a",
    ".episode a",
    ".post-content a",
    "main a",
]


def normalize(url: str) -> str:
    return url.strip().split("#")[0]


def is_same_domain(url: str, base_domain: str) -> bool:
    parsed = urlparse(url)
    return parsed.netloc == "" or parsed.netloc.endswith(base_domain)


def collect_links(page, base_domain: str) -> list[str]:
    links: set[str] = set()

    for selector in DEFAULT_SELECTORS:
        elements = page.query_selector_all(selector)
        for el in elements:
            href = el.get_attribute("href")
            if not href:
                continue
            full = page.url if href.startswith("#") else page.evaluate(
                "([base, href]) => new URL(href, base).toString()", [page.url, href]
            )
            full = normalize(full)
            if is_same_domain(full, base_domain):
                links.add(full)

    anchors = page.query_selector_all("a[href]")
    for el in anchors:
        href = el.get_attribute("href")
        if not href:
            continue
        full = page.evaluate("([base, href]) => new URL(href, base).toString()", [page.url, href])
        full = normalize(full)
        low = full.lower()
        if not is_same_domain(full, base_domain):
            continue
        if any(token in low for token in ["episode", "ep", "watch", "play", "פרק", "chapter"]):
            links.add(full)

    return sorted(links)


def export_cookies_netscape(context, output_path: Path) -> None:
    cookies = context.cookies()
    header = [
        "# Netscape HTTP Cookie File",
        "# Auto-generated from Playwright profile",
        "",
    ]
    lines = []
    for c in cookies:
        domain = c.get("domain", "")
        include_subdomains = "TRUE" if domain.startswith(".") else "FALSE"
        path = c.get("path", "/")
        secure = "TRUE" if c.get("secure") else "FALSE"
        expires = int(c.get("expires", 0)) if c.get("expires") else 0
        name = c.get("name", "")
        value = c.get("value", "")
        lines.append(
            "\t".join(
                [domain, include_subdomains, path, secure, str(expires), name, value]
            )
        )

    output_path.write_text("\n".join(header + lines) + "\n", encoding="utf-8")


def run(args: argparse.Namespace) -> None:
    season_url = args.season_url
    base_domain = urlparse(season_url).netloc.replace("www.", "")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    links_file = output_dir / "episode_links.txt"
    state_file = output_dir / "storage_state.json"
    cookies_file = output_dir / "nachos_cookies.txt"

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(Path(args.profile_dir).resolve()),
            headless=False,
            viewport={"width": 1440, "height": 900},
        )

        page = context.new_page()
        page.goto(season_url, wait_until="domcontentloaded")

        print("\nפתחת את הדפדפן.")
        print("אם יש Cloudflare/Login - פותרים ידנית פעם אחת ואז לוחצים Enter בטרמינל.")
        input("המשך? ")

        page.wait_for_load_state("networkidle")

        links = collect_links(page, base_domain)
        links_file.write_text("\n".join(links) + "\n", encoding="utf-8")

        state = context.storage_state()
        state_file.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        export_cookies_netscape(context, cookies_file)

        context.close()

    print(f"\nנמצאו {len(links)} לינקים ונשמרו ב: {links_file}")
    print(f"Storage state נשמר ב: {state_file}")
    print(f"Cookies נשמרו ב: {cookies_file}")
    print("\nדוגמה להוצאת לינקים ישירים עם yt-dlp:")
    print(f"yt-dlp --cookies {cookies_file} -a {links_file} --get-url > {output_dir / 'stream_links.txt'}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Collect episode links with minimal manual work")
    parser.add_argument("season_url", help="URL of the season / episodes listing page")
    parser.add_argument(
        "--profile-dir",
        default=".browser-profile",
        help="Chromium user profile directory for persistent cookies",
    )
    parser.add_argument(
        "--output-dir",
        default="output",
        help="Directory for extracted links/cookies/state",
    )
    return parser


if __name__ == "__main__":
    parser = build_parser()
    run(parser.parse_args())
