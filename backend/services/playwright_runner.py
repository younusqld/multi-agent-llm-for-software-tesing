import os
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pytest
from playwright.sync_api import sync_playwright


SITE_ROOT = Path("/workspace")


@pytest.fixture(scope="session")
def base_url():

    handler = partial(
        SimpleHTTPRequestHandler,
        directory=str(SITE_ROOT)
    )

    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:

        worker = Thread(
            target=server.serve_forever,
            daemon=True
        )
        worker.start()

        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            worker.join(timeout=5)


@pytest.fixture(scope="session")
def browser():

    with sync_playwright() as p:

        chromium = p.chromium.launch(
            headless=True,
            chromium_sandbox=True
        )

        try:
            yield chromium
        finally:
            chromium.close()


@pytest.fixture
def page(browser):

    context = browser.new_context()

    try:
        yield context.new_page()
    finally:
        context.close()


def main():

    if len(sys.argv) != 2:
        print("Expected one test file path", file=sys.stderr)
        return 2

    test_path = Path(sys.argv[1]).resolve()

    if (
        not test_path.is_relative_to(SITE_ROOT)
        or not test_path.is_file()
        or test_path.suffix.lower() != ".py"
    ):
        print("Invalid test file", file=sys.stderr)
        return 2

    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"

    config = Path("/tmp/playwright-pytest.ini")
    config.write_text("[pytest]\n", encoding="utf-8")

    return pytest.main(
        [
            str(test_path),
            "-v",
            "-p", "no:cacheprovider",
            "--noconftest",
            "--import-mode=importlib",
            "-c", str(config),
            "--rootdir", str(SITE_ROOT),
            "--basetemp", "/tmp/playwright-pytest"
        ],
        plugins=[sys.modules[__name__]]
    )


if __name__ == "__main__":
    sys.exit(main())