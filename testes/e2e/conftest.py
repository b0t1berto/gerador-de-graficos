"""Infraestrutura dos testes de interface (Playwright + Chromium).

Os testes abrem o site real (docs/) em um servidor local. Por padrão as
bibliotecas vêm das CDNs, como em produção. Em ambientes sem internet, defina
GRAPHLAB_VENDOR com uma pasta contendo cópias locais:

    $GRAPHLAB_VENDOR/pyodide/            Pyodide 0.29.5 completo
    $GRAPHLAB_VENDOR/katex/dist/         KaTeX 0.16.11
    $GRAPHLAB_VENDOR/plotly/plotly.min.js  Plotly.js 2.35.2
"""
import functools
import http.server
import mimetypes
import os
import re
import threading
from pathlib import Path
import pytest

playwright_sync = pytest.importorskip("playwright.sync_api")

RAIZ_DOCS = Path(__file__).resolve().parents[2] / "docs"
CDN = [
    (re.compile(r"^https://cdn\.jsdelivr\.net/pyodide/v0\.29\.5/full/(.+)$"), "pyodide"),
    (re.compile(r"^https://cdn\.jsdelivr\.net/npm/katex@0\.16\.11/dist/(.+)$"), "katex/dist"),
    (re.compile(r"^https://cdn\.jsdelivr\.net/npm/plotly\.js-dist-min@2\.35\.2/(.+)$"), "plotly"),
]


class _Silencioso(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="session")
def url_site():
    handler = functools.partial(_Silencioso, directory=str(RAIZ_DOCS))
    servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{servidor.server_address[1]}/index.html"
    servidor.shutdown()


@pytest.fixture(scope="session")
def navegador():
    with playwright_sync.sync_playwright() as p:
        nav = p.chromium.launch()
        yield nav
        nav.close()


def _rotear_cdn(contexto, vendor):
    def tratar(route):
        url = route.request.url.split("?")[0]
        for padrao, pasta in CDN:
            m = padrao.match(url)
            if m:
                arquivo = Path(vendor) / pasta / m.group(1)
                if arquivo.is_file():
                    tipo = mimetypes.guess_type(arquivo.name)[0] or "application/octet-stream"
                    if arquivo.suffix == ".wasm":
                        tipo = "application/wasm"
                    route.fulfill(status=200, body=arquivo.read_bytes(),
                                  headers={"content-type": tipo, "access-control-allow-origin": "*"})
                    return
        route.continue_()

    contexto.route(re.compile(r"^https://cdn\.jsdelivr\.net/.*"), tratar)


@pytest.fixture()
def pagina(navegador, url_site):
    """Página nova (armazenamento limpo) com o motor matemático já carregado."""
    contexto = navegador.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True)
    vendor = os.environ.get("GRAPHLAB_VENDOR")
    if vendor:
        _rotear_cdn(contexto, vendor)
    pg = contexto.new_page()
    erros = []
    pg.on("pageerror", lambda e: erros.append(str(e)))
    pg.on("console", lambda m: erros.append(m.text) if m.type == "error" else None)
    pg.erros = erros
    pg.goto(url_site)
    pg.wait_for_function("window.__graphlab && document.querySelector('#status').hidden", timeout=180_000)
    yield pg
    contexto.close()