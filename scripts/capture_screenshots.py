"""Capture the dbt docs lineage graph and the Streamlit dashboard.

Requires a local Chrome and Playwright. The docs site and the dashboard must
already be serving:

    dbt docs serve --port 8765 --no-browser
    streamlit run dashboard/app.py --server.port 8741 --server.headless true

Writes docs/figures/lineage.png and docs/figures/dashboard.png.
"""

import os
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / "docs" / "figures"
DOCS_URL = os.environ.get(
    "PLANTPULSE_DOCS_URL",
    "http://127.0.0.1:8765/#!/model/model.plantpulse.fact_asset_day",
)
DASHBOARD_URL = os.environ.get("PLANTPULSE_DASHBOARD_URL", "http://127.0.0.1:8741")


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True)
        capture_lineage(browser)
        capture_dashboard(browser)
        browser.close()


def capture_lineage(browser) -> None:
    page = browser.new_page(viewport={"width": 1600, "height": 1000})
    page.goto(DOCS_URL, wait_until="networkidle")
    page.locator('a[title="View Lineage Graph"]').click()
    page.locator("h6", has_text="Lineage Graph").wait_for()
    page.locator("a[data-large]").click()
    page.locator("#cy canvas").first.wait_for(state="attached")
    page.wait_for_timeout(1500)
    page.mouse.move(20, 20)
    page.add_style_tag(content=".tooltip { display: none !important; }")
    page.locator(".launcher-window").screenshot(path=str(FIGURES / "lineage.png"))
    page.close()


def capture_dashboard(browser) -> None:
    page = browser.new_page(viewport={"width": 1440, "height": 1280})
    page.goto(DASHBOARD_URL, wait_until="networkidle")
    page.get_by_text("PlantPulse").first.wait_for()
    page.get_by_text("Uptime and utilization").wait_for()
    page.add_style_tag(
        content=(
            "[data-testid='stToolbar'], [data-testid='stDecoration'], "
            "[data-testid='stStatusWidget'] { display: none !important; }"
        )
    )
    page.wait_for_timeout(800)
    page.locator("[data-testid='stAppViewContainer']").screenshot(
        path=str(FIGURES / "dashboard.png")
    )
    page.close()


if __name__ == "__main__":
    main()
