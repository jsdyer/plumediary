"""Exercise the built science explorer at a project subpath in Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    screenshots = ROOT / "browser-checks"
    screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT / "dist", Path(temporary) / "example-tool")
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=temporary))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page(viewport={"width": 1280, "height": 1000})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(f"http://127.0.0.1:{server.server_port}/example-tool/")
                page.locator('#loading').wait_for(state='hidden')
                assert page.locator('img.scene').count() == 2
                page.wait_for_function("Array.from(document.images).every(i => i.complete && i.naturalWidth === 680)")
                page.locator('#reveal').press('Home')
                assert '0% of 2021-06-21' in page.locator('#reveal').get_attribute('aria-valuetext')
                page.locator('#reveal').press('End')
                assert '100% of 2021-06-21' in page.locator('#reveal').get_attribute('aria-valuetext')
                page.locator('#mode').click()
                assert page.locator('img.scene:visible').count() == 2
                page.locator('#mode').click()
                page.locator('#reveal').fill('50')
                page.locator('#sensitivity button').last.click()
                assert page.locator('#lag').input_value()=='7'
                page.locator('#sensitivity button').first.click()
                assert '680 m³/s more' in page.locator('#result').inner_text()
                assert page.locator('#sensitivity tbody tr').count() == 5
                assert "higher flow" in page.locator('#lag-conclusion').inner_text()
                page.locator('#right').select_option('2021-06-14')
                assert "reverses" in page.locator('#lag-conclusion').inner_text()
                page.locator('#right').select_option('2021-06-28')
                page.locator('#swap').click()
                assert '680 m³/s less' in page.locator('#result').inner_text()
                page.locator('#lag').select_option('1')
                assert '2021-06-27' in page.locator('#scenes').inner_text()
                page.screenshot(path=str(screenshots / "desktop.png"), full_page=True)
                page.set_viewport_size({"width": 390, "height": 844})
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.screenshot(path=str(screenshots / "mobile.png"), full_page=True)
                assert not errors, errors
                browser.close()
            print("Browser checks passed: project subpath, filters, source evidence and mobile layout")
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
