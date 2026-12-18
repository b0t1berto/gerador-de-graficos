# GraphLab · gerador de gráficos

Calculadora gráfica que roda inteiramente no navegador. Digite funções (`x^2`, `f(x) = sin(x)`,
`1/x`, `x^2 + y^2`...) e veja os gráficos em um plano cartesiano interativo, em 2D e 3D.

O cálculo é feito pelo mecanismo Python do projeto (SymPy + NumPy), executado no navegador com
[Pyodide](https://pyodide.org). O gráfico é desenhado com Plotly.js e as fórmulas com KaTeX.
Não há servidor: o site é estático e fica hospedado no GitHub Pages.

**Acesse online: https://b0t1berto.github.io/gerador-de-graficos/**

## Como usar

- **Enter** adiciona a expressão; o campo é limpo e continua com o foco.
- Aceita `x^2` ou `f(x) = x^2`, multiplicação implícita (`2x + 3`, `(x+1)(x-2)`), `sin`/`sen`,
  `cos`, `tan`/`tg`, `sqrt`/`raiz`, `ln`, `exp`, `abs`, `pi`, `e`. Veja o botão de ajuda no app.
- Cada função tem cor própria; é possível ocultar, editar (clique na fórmula), renomear, mudar
  cor/espessura/traço, duplicar e excluir.
- Roda do mouse para zoom, arrastar para mover, duplo clique para a visão inicial.
- Expressões com `x` e `y` (como `x^2 + y^2`) são superfícies z = f(x, y) na visualização **3D**.
- Configurações: limites X/Y da janela, qualidade das curvas, proporção 1:1.
- Exemplos rápidos e histórico (guardado no `localStorage`); a sessão é restaurada ao reabrir.

## Executar localmente

```bash
cd docs
python3 -m http.server 8000      # abra http://localhost:8000
```

É preciso servir por HTTP (não funciona abrindo o `index.html` direto do disco, por causa do
Web Worker e dos módulos). Na primeira abertura o navegador baixa o Pyodide, NumPy e SymPy
(alguns segundos; depois ficam em cache).

## Publicação (GitHub Pages)

O site publicado em https://b0t1berto.github.io/gerador-de-graficos/ serve a pasta `docs/` do
repositório `gerador-de-graficos`. Para atualizar, basta enviar as alterações à branch principal:

```bash
git add .
git commit -m "Descreva a alteração"
git push
```

Em 1 a 2 minutos a nova versão está no ar. Se ainda aparecer a versão antiga, force o recarregamento
(Ctrl+Shift+R).

Configuração, caso precise refazer: em **Settings → Pages**, *Source*: **Deploy from a branch**,
*Branch*: `main` e pasta **/docs**.

Todos os caminhos da aplicação são relativos, então ela funciona no subcaminho
`/gerador-de-graficos/` sem nenhum ajuste.

## Arquitetura

```
docs/
  index.html, style.css          interface e estilos (tema claro/escuro por variáveis CSS)
  pyscript.toml                  manifesto do ambiente Python (Pyodide, pacotes, arquivos)
  js/
    main.js                      ponto de entrada: liga estado, painel, gráfico e motor
    estado.js                    estado único + notificações + persistência da sessão
    persistencia.js              localStorage (sessão e histórico), sempre protegido por try/catch
    motor.js                     cliente assíncrono do worker (promessas)
    worker.js                    Web Worker: carrega o Pyodide e expõe só 4 funções da ponte
    grafico.js                   Plotly 2D/3D, cache de curvas e reamostragem ao mover/zoom
    painel.js, expressoes.js     painel Álgebra e operações sobre expressões
    dialogos.js, ui.js           configurações/ajuda, dicas e avisos
    matematica.js, cores.js, icones.js, toml-mini.js
  python/
    validador.py  interpretador.py  avaliador.py  calculo.py  malha.py    (mecanismo original)
    curvas.py                    detecção de polos (assíntotas) para não ligar os dois lados
    ponte.py                     única porta de entrada usada pela interface
testes/                          pytest: mecanismo original + ponte + curvas
testes/e2e/                      testes de interface com Playwright (opcionais)
```

Fluxo: o texto digitado vai ao worker → `ponte.analisar` (interpretador por **AST**, sem `eval`/
`exec`, mais as validações originais) → `ponte.curva`/`superficie` (usam `calcular`, `avaliar` e
`Limites` existentes) → listas de números (com `NaN` onde não há valor real) → Plotly. O JavaScript
só consegue chamar as quatro funções públicas da ponte.

Decisões:

- **Pyodide direto em um Web Worker**, em vez do runtime do PyScript. O Pyodide 0.29.5 traz
  NumPy 2.2.5 e SymPy 1.13.3, compatíveis com o código (verificado). O PyScript em worker
  depende de cabeçalhos COOP/COEP (ou service worker), inviáveis no GitHub Pages; a comunicação
  por `postMessage` dispensa isso. O `pyscript.toml` segue o formato do PyScript e é lido pelo
  `worker.js`.
- **Reamostragem pela janela visível.** A curva é calculada em uma janela 3x mais larga que a
  visível (3000 pontos por padrão). Arrastar não recalcula; só zoom forte ou sair da janela pede
  novos pontos ao Python, para manter a precisão em qualquer escala.
- **Descontinuidades**: `1/x`, `tan(x)`, `1/x²` etc. têm os pontos vizinhos ao polo trocados por
  `NaN`; os `NaN` do avaliador (domínio de `sqrt`, `ln`) e o limite de 1e6 do `calcular` continuam
  valendo. Nada é desenhado ligando pontos inválidos.

Mudanças no mecanismo original (todas retrocompatíveis, testes originais intactos):

- `interpretador.py`: import relativo passou a funcionar também como módulo solto (navegador);
  `interpretar(texto, permitir_constante=False)` aceita funções constantes (`f(x) = 5`).
- `calculo.py`: `calcular(..., exigir_validos=True)`; com `False`, uma janela sem valores reais
  devolve só NaN e um aviso (necessário ao arrastar o gráfico para fora do domínio).

## Testes

```bash
pip install -r requirements.txt
pytest                      # mecanismo Python: 121 testes
```

Testes de interface (abrem o site real no Chromium e conferem os pontos desenhados contra o valor
matemático da função, descontinuidades, limites, zoom/arrasto, edição, ocultar/excluir, 3D, tema,
persistência, redimensionamento e celular):

```bash
pip install playwright && playwright install chromium
pytest --e2e testes/e2e     # precisa de internet (CDNs)
```

Sem internet, aponte `GRAPHLAB_VENDOR` para cópias locais (estrutura descrita em
`testes/e2e/conftest.py`).

## Dependências em tempo de execução (CDN)

Pyodide 0.29.5, Plotly.js 2.35.2 e KaTeX 0.16.11 (jsDelivr). Os ícones são Lucide, embutidos em
`js/icones.js`. Se o Plotly ou o Python não carregarem, a interface mostra uma mensagem com botão
para tentar novamente.

## Licença

Veja `LICENSE`.
