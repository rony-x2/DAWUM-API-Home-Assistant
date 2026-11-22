#!/usr/bin/env python3
"""Zeichen der Integration (Balken einer Umfrage auf neutralem Schieferblau) als PNG für brand/ rendern."""

import asyncio
from pathlib import Path

FARBE = "#6e78b4"
SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
    f'<rect width="24" height="24" rx="5.5" fill="{FARBE}"/>'
    '<g fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M7 17.5v-5M10.7 17.5V7.5M14.3 17.5v-7M18 17.5v-3.5M5 17.5h15"/></g></svg>'
)
ZIEL = Path(__file__).resolve().parent.parent / "custom_components" / "dawum" / "brand"


async def main() -> None:
    from playwright.async_api import async_playwright

    ZIEL.mkdir(exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, px in (("icon.png", 256), ("icon@2x.png", 512)):
            seite = await b.new_page(viewport={"width": px, "height": px})
            svg = SVG.replace("<svg ", f'<svg width="{px}" height="{px}" ', 1)
            await seite.set_content(f'<html><body style="margin:0;background:transparent">{svg}</body></html>')
            await seite.screenshot(path=str(ZIEL / name), omit_background=True)
        await b.close()


if __name__ == "__main__":
    asyncio.run(main())
