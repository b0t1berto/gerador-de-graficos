"""Testes de interface: abrem o site no Chromium e conferem o que o usuário vê.

Verificam também a matemática: os pontos desenhados pelo Plotly são comparados
com o valor real da função, não apenas com a presença de uma curva.
"""
import math
import pytest

TEMPO = 30_000


def adicionar(pg, texto, esperado=None):
    antes = pg.locator("#lista .linha").count()
    pg.fill("#entrada", texto)
    pg.press("#entrada", "Enter")
    pg.wait_for_function(f"document.querySelectorAll('#lista .linha').length === {antes + 1}", timeout=TEMPO)
    esperar_tracos(pg, esperado if esperado is not None else visiveis(pg))


def visiveis(pg):
    return pg.evaluate("window.__graphlab.estado.expressoes.filter(e => e.visivel && e.dim === 2).length")


def esperar_tracos(pg, n):
    pg.wait_for_function(
        f"(() => {{ const g = document.getElementById('grafico'); return g.data && g.data.length === {n}; }})()",
        timeout=TEMPO)


def tracos(pg):
    return pg.evaluate(
        "document.getElementById('grafico').data.map(d => ({nome: d.name, cor: d.line && d.line.color, x: Array.from(d.x), y: Array.from(d.y)}))")


def visao(pg):
    return pg.evaluate(
        "(() => { const l = document.getElementById('grafico')._fullLayout; return {x: l.xaxis.range, y: l.yaxis.range}; })()")


def finito(v):
    return v is not None and not math.isnan(v)


def pares_ligados(t):
    """Pares de pontos vizinhos ambos finitos (os que o Plotly liga com um segmento)."""
    return [(i, t["x"][i], t["y"][i], t["y"][i + 1]) for i in range(len(t["x"]) - 1)
            if finito(t["y"][i]) and finito(t["y"][i + 1])]


def test_carrega_limpo(pagina):
    assert pagina.locator("#lista .linha").count() == 0
    assert pagina.locator("#vazio").is_visible()
    assert pagina.evaluate("document.getElementById('grafico').data.length") == 0
    assert pagina.erros == []


@pytest.mark.parametrize("texto,funcao", [
    ("x^2", lambda x: x ** 2),
    ("2x + 3", lambda x: 2 * x + 3),
    ("sin(x)", math.sin),
    ("cos(x)", math.cos),
    ("exp(x)", math.exp),
    ("abs(x)", abs),
    ("(x + 1)(x - 2)", lambda x: (x + 1) * (x - 2)),
    ("x^3 - 4x + 2", lambda x: x ** 3 - 4 * x + 2),
])
def test_curva_corresponde_a_expressao(pagina, texto, funcao):
    adicionar(pagina, texto)
    t = tracos(pagina)[0]
    pontos = [(x, y) for x, y in zip(t["x"], t["y"]) if finito(y)]
    assert len(pontos) > 1000
    assert max(abs(y - funcao(x)) for x, y in pontos) < 1e-6 * max(1, max(abs(y) for _, y in pontos))


def test_fluxo_de_uso_do_enunciado(pagina):
    pagina.fill("#entrada", "x^2")
    pagina.press("#entrada", "Enter")
    pagina.wait_for_selector("#lista .linha")
    assert pagina.input_value("#entrada") == ""
    assert pagina.evaluate("document.activeElement.id") == "entrada"
    esperar_tracos(pagina, 1)
    adicionar(pagina, "2x + 1")
    assert len(tracos(pagina)) == 2
    cores = [t["cor"] for t in tracos(pagina)]
    assert len(set(cores)) == 2
    # ocultar a primeira mantém a segunda
    pagina.locator("#lista .linha").first.locator(".marcador").click()
    esperar_tracos(pagina, 1)
    assert tracos(pagina)[0]["nome"] == "g"
    pagina.locator("#lista .linha").first.locator(".marcador").click()
    esperar_tracos(pagina, 2)


def test_ordem_e_cores_consistentes(pagina):
    for t in ["x", "x^2", "x^3"]:
        adicionar(pagina, t)
    assert [t["cor"] for t in tracos(pagina)] == ["#2563EB", "#DC5555", "#16A36A"]
    assert [t["nome"] for t in tracos(pagina)] == ["f", "g", "h"]


@pytest.mark.parametrize("texto", ["sin(", "x = ", "foo(x)", "x++y", "", "x^", "sqrt(-1)", "x + z", "((x)"])
def test_expressao_invalida_nao_entra(pagina, texto):
    pagina.fill("#entrada", texto)
    pagina.press("#entrada", "Enter")
    pagina.wait_for_selector("#entrada-erro:not([hidden])")
    assert pagina.locator("#lista .linha").count() == 0
    assert pagina.evaluate("document.getElementById('grafico').data.length") == 0
    mensagem = pagina.inner_text("#entrada-erro")
    assert mensagem and "Traceback" not in mensagem and "Error" not in mensagem
    assert pagina.get_attribute("#campo", "data-invalido") == "true"
    pagina.fill("#entrada", "x")
    assert pagina.locator("#entrada-erro").is_hidden()


def test_nome_repetido_e_recusado(pagina):
    adicionar(pagina, "f(x) = x^2")
    pagina.fill("#entrada", "f(x) = x")
    pagina.press("#entrada", "Enter")
    pagina.wait_for_selector("#entrada-erro:not([hidden])")
    assert "já está em uso" in pagina.inner_text("#entrada-erro")
    assert pagina.locator("#lista .linha").count() == 1


def test_dominio_sqrt_e_ln(pagina):
    adicionar(pagina, "sqrt(x)")
    adicionar(pagina, "ln(x)")
    raiz, ln = tracos(pagina)
    for t, limite in ((raiz, 0), (ln, 0)):
        for x, y in zip(t["x"], t["y"]):
            if x < limite or (t is ln and x == 0):
                assert not finito(y), (t["nome"], x, y)
    assert any(finito(y) and x > 0 for x, y in zip(raiz["x"], raiz["y"]))
    assert all(abs(y - math.sqrt(x)) < 1e-9 for x, y in zip(raiz["x"], raiz["y"]) if finito(y))
    assert all(abs(y - math.log(x)) < 1e-9 for x, y in zip(ln["x"], ln["y"]) if finito(y))


@pytest.mark.parametrize("texto", ["1/x", "tan(x)", "1/x^2", "1/(x-2)"])
def test_sem_linha_atravessando_descontinuidade(pagina, texto):
    adicionar(pagina, texto)
    t = tracos(pagina)[0]
    assert sum(1 for y in t["y"] if not finito(y)) >= 2
    for _, _, a, b in pares_ligados(t):
        assert not (a * b < 0 and min(abs(a), abs(b)) > 5), (a, b)
    if texto == "tan(x)":
        lacunas = [x for x, y in zip(t["x"], t["y"]) if not finito(y)]
        for x in lacunas:
            k = round((x - math.pi / 2) / math.pi)
            assert abs(x - (math.pi / 2 + k * math.pi)) < 0.1


def test_ocultar_mostrar_excluir(pagina):
    adicionar(pagina, "x")
    adicionar(pagina, "x^2")
    adicionar(pagina, "x^3")
    linhas = pagina.locator("#lista .linha")
    linhas.nth(1).locator(".marcador").click()
    esperar_tracos(pagina, 2)
    assert [t["nome"] for t in tracos(pagina)] == ["f", "h"]
    assert linhas.nth(1).get_attribute("data-oculta") == "true"
    linhas.nth(1).locator(".marcador").click()
    esperar_tracos(pagina, 3)
    linhas.nth(0).hover()
    linhas.nth(0).locator('[aria-label="Excluir"]').click()
    esperar_tracos(pagina, 2)
    assert pagina.locator("#lista .linha").count() == 2
    assert [t["nome"] for t in tracos(pagina)] == ["g", "h"]


def test_editar_atualiza_so_a_funcao_editada(pagina):
    adicionar(pagina, "x")
    adicionar(pagina, "x^2")
    antes = tracos(pagina)
    linha = pagina.locator("#lista .linha").nth(1)
    linha.locator(".formula").click()
    campo = linha.locator("input")
    assert campo.input_value() == "g(x) = x^2"
    campo.fill("g(x) = x^3")
    campo.press("Enter")
    pagina.wait_for_function(
        "document.getElementById('grafico').data[1].y[2900] !== undefined && "
        "Math.abs(document.getElementById('grafico').data[1].y[2900] - Math.pow(document.getElementById('grafico').data[1].x[2900], 3)) < 1e-6")
    depois = tracos(pagina)
    assert depois[0]["y"] == antes[0]["y"] and depois[0]["cor"] == antes[0]["cor"]
    assert depois[1]["cor"] == antes[1]["cor"]
    assert "x^{3}" in pagina.evaluate("window.__graphlab.estado.expressoes[1].latex")


def test_edicao_invalida_mantem_a_original(pagina):
    adicionar(pagina, "x^2")
    linha = pagina.locator("#lista .linha").first
    linha.locator(".formula").click()
    linha.locator("input").fill("f(x) = sin(")
    linha.locator("input").press("Enter")
    linha.locator(".linha-msg-erro:not([hidden])").wait_for()
    linha.locator("input").press("Escape")
    assert pagina.evaluate("window.__graphlab.estado.expressoes[0].corpo") == "x^2"
    assert pagina.locator("#lista .linha .formula").count() == 1


def test_renomear_e_cor_e_estilo(pagina):
    adicionar(pagina, "x^2")
    linha = pagina.locator("#lista .linha").first
    linha.hover()
    linha.locator('[aria-label="Mais opções"]').click()
    menu = pagina.locator(".menu")
    menu.locator("input[type=text]").fill("parab")
    menu.locator("input[type=text]").press("Enter")
    assert pagina.evaluate("window.__graphlab.estado.expressoes[0].nome") == "parab"
    linha.hover()
    linha.locator('[aria-label="Mais opções"]').click()
    pagina.locator('.menu [aria-label="Roxo"]').click()
    pagina.wait_for_function("document.getElementById('grafico').data[0].line.color === '#8B5CF6'")
    linha.hover()
    linha.locator('[aria-label="Mais opções"]').click()
    pagina.locator('.menu button:has-text("Tracejado")').click()
    pagina.wait_for_function("document.getElementById('grafico').data[0].line.dash === 'dash'")
    assert pagina.evaluate("document.getElementById('grafico').data[0].name") == "parab"


def test_esc_fecha_menu(pagina):
    adicionar(pagina, "x")
    pagina.locator("#lista .linha").first.hover()
    pagina.locator('[aria-label="Mais opções"]').click()
    assert pagina.locator(".menu").count() == 1
    pagina.keyboard.press("Escape")
    assert pagina.locator(".menu").count() == 0


def test_limites_de_visualizacao(pagina):
    adicionar(pagina, "x^2")
    pagina.click("#btn-config")
    pagina.uncheck("#c-proporcao")
    pagina.fill("#j-xmin", "-5")
    pagina.fill("#j-xmax", "5")
    pagina.fill("#j-ymin", "-2")
    pagina.fill("#j-ymax", "30")
    pagina.click("#form-janela button[type=submit]")
    pagina.wait_for_function(
        "(() => { const r = document.getElementById('grafico')._fullLayout.yaxis.range; return Math.abs(r[1] - 30) < 1e-6; })()")
    v = visao(pagina)
    assert v["x"] == pytest.approx([-5, 5]) and v["y"] == pytest.approx([-2, 30])


def test_limites_invalidos_mostram_erro(pagina):
    pagina.click("#btn-config")
    pagina.fill("#j-xmin", "10")
    pagina.fill("#j-xmax", "-10")
    pagina.click("#form-janela button[type=submit]")
    pagina.wait_for_selector("#j-erro:not([hidden])")
    assert pagina.inner_text("#j-erro") == "xmin deve ser menor que xmax."
    pagina.fill("#j-xmin", "abc")
    pagina.click("#form-janela button[type=submit]")
    assert "números" in pagina.inner_text("#j-erro")
    pagina.keyboard.press("Escape")
    assert not pagina.evaluate("document.getElementById('dlg-config').open")


def test_zoom_pelos_botoes_e_roda(pagina):
    adicionar(pagina, "sin(x)")
    inicial = visao(pagina)
    larg = inicial["x"][1] - inicial["x"][0]
    pagina.click("#ft-mais")
    pagina.wait_for_function(f"(() => {{ const r = document.getElementById('grafico')._fullLayout.xaxis.range; return (r[1]-r[0]) < {larg * 0.9}; }})()")
    pagina.click("#ft-menos")
    pagina.click("#ft-menos")
    pagina.wait_for_function(f"(() => {{ const r = document.getElementById('grafico')._fullLayout.xaxis.range; return (r[1]-r[0]) > {larg * 1.1}; }})()")
    box = pagina.locator("#grafico").bounding_box()
    pagina.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    antes = visao(pagina)["x"]
    pagina.mouse.wheel(0, -400)
    pagina.wait_for_function(f"(() => {{ const r = document.getElementById('grafico')._fullLayout.xaxis.range; return (r[1]-r[0]) < {antes[1] - antes[0] - 0.01}; }})()")


def test_arrastar_move_o_plano_e_recalcula(pagina):
    adicionar(pagina, "x^2")
    box = pagina.locator("#grafico").bounding_box()
    cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    antes = visao(pagina)["x"]
    for _ in range(3):
        pagina.mouse.move(cx + 300, cy)
        pagina.mouse.down()
        pagina.mouse.move(cx - 300, cy, steps=8)
        pagina.mouse.up()
    pagina.wait_for_timeout(500)
    depois = visao(pagina)["x"]
    assert depois[0] > antes[0] + 20
    pagina.wait_for_function(
        "(() => { const g = document.getElementById('grafico'); const r = g._fullLayout.xaxis.range;"
        " const x = g.data[0].x; return x[0] <= r[0] && x[x.length-1] >= r[1]; })()")
    t = tracos(pagina)[0]
    assert all(abs(y - x * x) < 1e-6 * max(1, y) for x, y in zip(t["x"], t["y"]))


def test_inicio_e_ajustar(pagina):
    adicionar(pagina, "x^2")
    pagina.click("#ft-mais")
    pagina.click("#ft-mais")
    pagina.click("#ft-inicio")
    pagina.wait_for_function(
        "(() => { const r = document.getElementById('grafico')._fullLayout.yaxis.range; return Math.abs(r[0] + 10) < 0.3 && Math.abs(r[1] - 10) < 0.3; })()")
    assert visao(pagina)["x"][1] > 10
    pagina.click("#ft-ajustar")
    pagina.wait_for_function("window.__graphlab.estado.proporcao === false")
    pagina.wait_for_function(
        "(() => { const r = document.getElementById('grafico')._fullLayout.yaxis.range; return r[1] > 100 && r[0] <= 0; })()")


def test_grade_e_eixos(pagina):
    pagina.click("#ft-grade")
    pagina.wait_for_function("document.getElementById('grafico')._fullLayout.xaxis.showgrid === false")
    pagina.click("#ft-grade")
    pagina.click("#ft-eixos")
    pagina.wait_for_function("document.getElementById('grafico')._fullLayout.xaxis.zeroline === false")
    assert pagina.evaluate("document.getElementById('grafico')._fullLayout.xaxis.showticklabels") is False
    assert pagina.get_attribute("#ft-eixos", "aria-pressed") == "false"


def test_hover_mostra_nome_e_coordenadas(pagina):
    adicionar(pagina, "x^2")
    box = pagina.locator("#grafico").bounding_box()
    ponto = pagina.evaluate(
        "(() => { const l = document.getElementById('grafico')._fullLayout; const xa = l.xaxis, ya = l.yaxis;"
        " return [xa._offset + xa.l2p(2), ya._offset + ya.l2p(4)]; })()")
    pagina.mouse.move(box["x"] + ponto[0], box["y"] + ponto[1])
    pagina.mouse.move(box["x"] + ponto[0] + 1, box["y"] + ponto[1] + 1)
    pagina.wait_for_selector(".hoverlayer .hovertext")
    texto = pagina.locator(".hoverlayer .hovertext").first.text_content()
    assert "f(x)" in texto and "x = " in texto and "y = " in texto


def test_captura_de_imagem(pagina):
    adicionar(pagina, "x^2")
    with pagina.expect_download(timeout=TEMPO) as info:
        pagina.click("#ft-capturar")
    assert info.value.suggested_filename.endswith(".png")


def test_tema_escuro_persiste(pagina):
    pagina.click("#btn-tema")
    assert pagina.evaluate("document.documentElement.dataset.tema") == "escuro"
    pagina.wait_for_function(
        "document.getElementById('grafico')._fullLayout.paper_bgcolor === getComputedStyle(document.documentElement).getPropertyValue('--grafico-fundo').trim()")
    pagina.wait_for_timeout(400)
    pagina.reload()
    pagina.wait_for_function("window.__graphlab && document.querySelector('#status').hidden", timeout=180_000)
    assert pagina.evaluate("document.documentElement.dataset.tema") == "escuro"


def test_sessao_e_historico_persistem(pagina):
    adicionar(pagina, "f(x) = x^2")
    adicionar(pagina, "sin(x)")
    pagina.wait_for_timeout(400)
    pagina.reload()
    pagina.wait_for_function("window.__graphlab && document.querySelector('#status').hidden", timeout=180_000)
    assert pagina.locator("#lista .linha").count() == 2
    esperar_tracos(pagina, 2)
    pagina.click("#aba-historico")
    chips = pagina.locator("#chips .chip").all_inner_texts()
    assert chips == ["sin(x)", "f(x) = x^2"]
    pagina.click('#chips .chip:has-text("f(x) = x^2")')
    assert pagina.input_value("#entrada") == "f(x) = x^2"


def test_exemplos_adicionam_direto(pagina):
    pagina.click('#chips .chip:has-text("1/x")')
    pagina.wait_for_selector("#lista .linha")
    esperar_tracos(pagina, 1)
    assert pagina.evaluate("window.__graphlab.estado.expressoes[0].corpo") == "1/x"


def test_superficie_3d(pagina):
    pagina.click('[data-modo="3d"]')
    adicionar(pagina, "x^2 + y^2", esperado=1)
    t = pagina.evaluate(
        "(() => { const d = document.getElementById('grafico').data[0]; return {tipo: d.type, x: Array.from(d.x), y: Array.from(d.y), z: d.z.map(r => Array.from(r))}; })()")
    assert t["tipo"] == "surface"
    for i in range(0, len(t["y"]), 7):
        for j in range(0, len(t["x"]), 7):
            assert t["z"][i][j] == pytest.approx(t["x"][j] ** 2 + t["y"][i] ** 2, abs=1e-9)
    pagina.click('[data-modo="2d"]')
    pagina.wait_for_function("document.getElementById('grafico').data.length === 0")
    assert "Abrir em 3D" in pagina.inner_text("#lista .linha")


def test_funcao_so_de_x_em_3d_e_extrudada(pagina):
    adicionar(pagina, "x^2")
    pagina.click('[data-modo="3d"]')
    pagina.wait_for_function("document.getElementById('grafico').data?.[0]?.type === 'surface'", timeout=TEMPO)
    z = pagina.evaluate("document.getElementById('grafico').data[0].z.map(r => Array.from(r))")
    assert z[0] == pytest.approx(z[40]) and z[10][5] == pytest.approx(z[70][5])


def test_redimensionamento(pagina):
    adicionar(pagina, "x^2")
    larg = pagina.evaluate("document.getElementById('grafico')._fullLayout.width")
    pagina.set_viewport_size({"width": 900, "height": 700})
    pagina.wait_for_function(f"document.getElementById('grafico')._fullLayout.width < {larg - 100}")
    v = visao(pagina)
    assert (v["x"][1] - v["x"][0]) / (v["y"][1] - v["y"][0]) == pytest.approx(
        pagina.evaluate("(() => { const l = document.getElementById('grafico')._fullLayout; return (l.xaxis._length) / (l.yaxis._length); })()"), rel=0.02)


def test_recolher_painel_e_modo_foco(pagina):
    larg = pagina.evaluate("document.getElementById('grafico').getBoundingClientRect().width")
    pagina.click("#btn-recolher")
    pagina.wait_for_function(f"document.getElementById('grafico').getBoundingClientRect().width > {larg + 200}")
    pagina.click("#ft-painel")
    pagina.wait_for_function(f"Math.abs(document.getElementById('grafico').getBoundingClientRect().width - {larg}) < 2")
    pagina.click("#btn-foco")
    assert pagina.locator("#barra").is_hidden()
    pagina.keyboard.press("Escape")
    assert pagina.locator("#barra").is_visible()


def test_teclado_foco_inicial_e_atalho(pagina):
    pagina.locator("body").click(position={"x": 700, "y": 400})
    pagina.keyboard.press("/")
    assert pagina.evaluate("document.activeElement.id") == "entrada"


def test_celular_sem_rolagem_horizontal(navegador, url_site):
    contexto = navegador.new_context(viewport={"width": 390, "height": 800}, has_touch=True, is_mobile=True)
    import os
    from .conftest import _rotear_cdn
    if os.environ.get("GRAPHLAB_VENDOR"):
        _rotear_cdn(contexto, os.environ["GRAPHLAB_VENDOR"])
    pg = contexto.new_page()
    pg.goto(url_site)
    pg.wait_for_function("window.__graphlab && document.querySelector('#status').hidden", timeout=180_000)
    assert pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert pg.locator("#entrada").is_visible()
    pg.fill("#entrada", "x^2")
    pg.press("#entrada", "Enter")
    pg.wait_for_selector("#lista .linha")
    assert pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert pg.evaluate("document.getElementById('grafico').getBoundingClientRect().height") > 300
    pg.click("#btn-gaveta")
    assert pg.locator("#entrada").is_hidden()
    pg.click("#btn-gaveta")
    assert pg.locator("#entrada").is_visible()
    contexto.close()