"""Capture the public examples from a running offline workbench."""

from argparse import ArgumentParser
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PANELS = {"process": "#graph-panel", "kpis": "#kpi-panel", "recommendations": "#score-panel"}


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="directory for the PNG screenshots")
    parser.add_argument("--url", default="http://127.0.0.1:8001/", help="URL of the offline workbench")
    parser.add_argument("--channel", help="installed Chromium channel, such as msedge or chrome")
    args = parser.parse_args()

    try:
        from playwright.sync_api import expect, sync_playwright
    except ModuleNotFoundError as error:
        if error.name != "playwright":
            raise
        parser.exit(1, "Install the optional runner with python -m pip install playwright.\n")

    args.output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=args.channel)
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 960}, reduced_motion="reduce")
            for process_id in ("P001", "P002", "P003"):
                page.goto(args.url)
                page.locator(f'[data-example-id="{process_id}"]').click()
                expect(page.locator("#process-graph h3").first).to_be_visible()
                page.locator("#run-scoring").click()
                model_details = page.locator("#model-panel > summary")
                model_details.click()
                expect(page.locator("#model-panel-resolution")).to_contain_text("rules_fallback")
                model_details.click()
                expect(page.locator("#step-scores > li")).to_have_count(page.locator("#process-graph h3").count())
                if process_id == "P001":
                    page.locator("#scenario-file-tools > summary").click()
                    page.locator("#scenario-file").set_input_files(ROOT / "case_files/scenario_P001_to_be.json")
                    page.locator('#scenario-import button[type="submit"]').click()
                    expect(page.locator("#export-scenario")).to_be_visible()

                page.locator("#step-scores > li").first.locator("summary").first.click()
                page.evaluate("document.fonts.ready.then(() => null)")
                for name, selector in PANELS.items():
                    path = args.output / f"{process_id}-{name}.png"
                    page.locator(selector).screenshot(path=path, animations="disabled")
                    print(path)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
