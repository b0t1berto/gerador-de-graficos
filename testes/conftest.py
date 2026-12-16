import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "docs" / "python"))


def pytest_addoption(parser):
    parser.addoption("--e2e", action="store_true", default=False,
                     help="inclui os testes de interface (Playwright/Chromium) em testes/e2e")


def pytest_ignore_collect(collection_path, config):
    if "e2e" in collection_path.parts and not config.getoption("--e2e"):
        return True