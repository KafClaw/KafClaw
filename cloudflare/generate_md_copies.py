#!/usr/bin/env python3
"""Regenerate docs/agent-md wrappers, sitemap.xml and llms-full.txt from docs/**/*.md.

This folder is not part of the GitHub Pages (docs/) build. Re-run from the
repo root after adding or renaming a docs page:

    python3 cloudflare/generate_md_copies.py
"""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
AGENT = DOCS / "agent-md"
SITE = "https://kafclaw.scalytics.io"
KEY_URLS = {
    "/",
    "/start-here/getting-started/",
    "/start-here/user-manual/",
    "/agent-concepts/",
    "/collaboration/group-kafka-operations/",
    "/architecture-security/architecture-detailed/",
    "/operations-admin/",
    "/reference/",
}


def strip_fm(text: str) -> tuple[str, str]:
    if text.startswith("---"):
        match = re.match(r"^---\n.*?\n---\n?", text, re.S)
        if match:
            return match.group(0), text[match.end() :]
    return "", text


def pretty_url(rel: Path) -> str:
    parts = rel.with_suffix("").parts
    if parts[-1] == "index":
        if len(parts) == 1:
            return "/"
        return "/" + "/".join(parts[:-1]) + "/"
    return "/" + "/".join(parts) + "/"


def md_permalink(url: str) -> str:
    if url == "/":
        return "/index.md"
    return url + "index.md"


def lastmod(path: Path) -> str:
    try:
        out = subprocess.check_output(
            ["git", "log", "-1", "--format=%cI", "--", str(path)],
            cwd=ROOT,
            text=True,
        ).strip()
    except subprocess.CalledProcessError:
        out = ""
    return out[:10] if out else "2026-11-29"


def main() -> int:
    if AGENT.exists():
        shutil.rmtree(AGENT)
    AGENT.mkdir()

    pages = []
    for path in sorted(DOCS.rglob("*.md")):
        rel = path.relative_to(DOCS)
        if any(part.startswith("_") or part == "agent-md" for part in rel.parts):
            continue
        text = path.read_text(encoding="utf-8")
        front, body = strip_fm(text)
        title_m = re.search(r"^title:\s*(.+)$", front, re.M)
        title = title_m.group(1).strip().strip('"') if title_m else rel.stem.replace("-", " ").title()
        url = pretty_url(rel)
        if "{% raw %}" in body or "{% endraw %}" in body:
            raise SystemExit(f"raw tags already in {rel}, handle manually")
        slug = "home" if url == "/" else url.strip("/").replace("/", "-")
        dest = AGENT / f"{slug}.html"
        dest.write_text(
            "---\n"
            "layout: null\n"
            "sitemap: false\n"
            f"permalink: {md_permalink(url)}\n"
            "---\n"
            "{% raw %}\n"
            f"{body.rstrip()}\n"
            "{% endraw %}\n"
        )
        pages.append({"title": title, "url": url, "body": body, "lastmod": lastmod(path)})

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for page in pages:
        loc = SITE + "/" if page["url"] == "/" else SITE + page["url"]
        lines.append("  <url>")
        lines.append(f"    <loc>{loc}</loc>")
        lines.append(f"    <lastmod>{page['lastmod']}</lastmod>")
        lines.append("  </url>")
    lines.append("</urlset>\n")
    (DOCS / "sitemap.xml").write_text("\n".join(lines))

    parts = [(DOCS / "llms.txt").read_text().rstrip(), ""]
    ordered = [p for p in pages if p["url"] in KEY_URLS] + [p for p in pages if p["url"] not in KEY_URLS]
    for page in ordered:
        parts.append(
            f"\n\n---\n\n# {page['title']}\n\n"
            f"Canonical page: {SITE}{page['url']}\n\n"
            f"{page['body'].rstrip()}\n"
        )
    (DOCS / "llms-full.txt").write_text("".join(parts))
    print(f"wrote {len(pages)} wrappers, sitemap.xml and llms-full.txt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
