import * as motor from "./motor.js";
import { PALETA } from "./cores.js";
import { assinar, buscar, estado, removerExpressao } from "./estado.js";
import * as expressoes from "./expressoes.js";
import { icone } from "./icones.js";
import { latexDaExpressao, renderizar, textoDaExpressao } from "./matematica.js";
import { lerHistorico, limparHistorico } from "./persistencia.js";

const EXEMPLOS = [
  ["Quadrática", "x^2", "x²"],
  ["Linear", "2x + 3", "2x + 3"],
  ["Cúbica", "x^3 - 2x", "x³ − 2x"],
  ["Seno", "sin(x)", "sen(x)"],
  ["Cosseno", "cos(x)", "cos(x)"],
  ["Tangente", "tan(x)", "tan(x)"],
  ["Exponencial", "exp(x)", "eˣ"],
  ["Logarítmica", "ln(x)", "ln(x)"],
  ["Raiz quadrada", "sqrt(x)", "√x"],
  ["Racional", "1/x", "1/x"],
  ["Superfície (3D)", "x^2 + y^2", "x² + y²"],
];

const $ = (id) => document.getElementById(id);
const el = (tag, classe, atributos = {}) => {
  const n = document.createElement(tag);
  if (classe) n.className = classe;
  Object.entries(atributos).forEach(([k, v]) => n.setAttribute(k, v));
  return n;
};

export class Painel {
  constructor({ aviso }) {
    this.aviso = aviso;
    this.lista = $("lista");
    this.entrada = $("entrada");
    this.campo = $("campo");
    this.erro = $("entrada-erro");
    this.previa = $("previa");
    this.editando = null;
    this.menu = null;
    this.aba = "exemplos";
    this.ocupado = false;
    this.temporizadorPrevia = null;
  }

  iniciar() {
    $("form-entrada").addEventListener("submit", (e) => { e.preventDefault(); this.enviar(); });
    this.entrada.addEventListener("input", () => { this.limparErro(); this.agendarPrevia(); });
    $("btn-nova").addEventListener("click", () => { this.abrirGaveta(); this.entrada.focus(); this.entrada.select(); });
    $("aba-exemplos").addEventListener("click", () => this.trocarAba("exemplos"));
    $("aba-historico").addEventListener("click", () => this.trocarAba("historico"));
    $("btn-limpar-hist").addEventListener("click", () => { limparHistorico(); this.desenharChips(); });
    document.addEventListener("pointerdown", (e) => { if (this.menu && !this.menu.contains(e.target) && !e.target.closest("[data-abre-menu]")) this.fecharMenu(); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") this.fecharMenu(); });

    assinar((tipo, dados) => {
      if (tipo !== "expressoes") return;
      if (dados.acao === "adicionar") this.anexarLinha(buscar(dados.id));
      else if (dados.acao === "remover") this.removerLinha(dados.id);
      else this.atualizarLinha(dados.id);
      this.atualizarVazio();
    });

    estado.expressoes.forEach((e) => this.anexarLinha(e, false));
    this.atualizarVazio();
    this.desenharChips();
  }


  async enviar() {
    const texto = this.entrada.value.trim();
    if (this.ocupado) return;
    if (!texto) { this.mostrarErro("Digite uma função, por exemplo: f(x) = x²."); return; }
    this.ocupado = true;
    $("btn-adicionar").classList.add("carregando");
    const r = await expressoes.criar(texto);
    $("btn-adicionar").classList.remove("carregando");
    this.ocupado = false;
    if (!r.ok) { this.mostrarErro(r.erro); this.entrada.focus(); return; }
    this.entrada.value = "";
    this.limparErro();
    this.esconderPrevia();
    this.desenharChips();
    this.aviso(`${r.expr.nome}(${r.expr.vars.length === 2 ? "x, y" : "x"}) adicionada`);
    this.entrada.focus();
  }

  mostrarErro(texto) {
    this.esconderPrevia();
    this.erro.textContent = texto;
    this.erro.hidden = false;
    this.campo.dataset.invalido = "true";
    this.entrada.setAttribute("aria-invalid", "true");
  }

  limparErro() {
    this.erro.hidden = true;
    delete this.campo.dataset.invalido;
    this.entrada.removeAttribute("aria-invalid");
  }

  esconderPrevia() {
    this.previa.hidden = true;
    this.previa.textContent = "";
  }

  agendarPrevia() {
    clearTimeout(this.temporizadorPrevia);
    const texto = this.entrada.value.trim();
    if (!texto || motor.estado() !== "pronto") { this.esconderPrevia(); return; }
    this.temporizadorPrevia = setTimeout(async () => {
      const r = await motor.analisar(texto);
      if (this.entrada.value.trim() !== texto || !this.erro.hidden) return;
      if (!r.ok) { this.esconderPrevia(); return; }
      renderizar(this.previa, `${r.nome || "y"}${r.nome ? `(${r.variaveis.length === 2 ? "x, y" : "x"})` : ""} = ${r.latex}`);
      this.previa.hidden = false;
    }, 220);
  }


  atualizarVazio() {
    $("vazio").hidden = estado.expressoes.length > 0;
  }

  anexarLinha(expr, rolar = true) {
    const li = this.criarLinha(expr);
    this.lista.append(li);
    if (rolar) li.scrollIntoView({ block: "nearest" });
  }

  removerLinha(id) {
    if (this.editando === id) this.editando = null;
    this.fecharMenu();
    this.linha(id)?.remove();
  }

  atualizarLinha(id) {
    const antiga = this.linha(id);
    const expr = buscar(id);
    if (!antiga || !expr) return;
    if (this.editando === id) {
      this.sincronizarMarcador(antiga, expr);
      return;
    }
    antiga.replaceWith(this.criarLinha(expr));
  }

  linha(id) {
    return this.lista.querySelector(`[data-id="${id}"]`);
  }

  sincronizarMarcador(li, expr) {
    const m = li.querySelector(".marcador");
    m.style.setProperty("--cor", expr.cor);
    m.setAttribute("aria-pressed", String(expr.visivel));
    li.dataset.oculta = String(!expr.visivel);
  }

  criarLinha(expr) {
    const li = el("li", "linha");
    li.dataset.id = expr.id;

    const marcador = el("button", "marcador", { type: "button" });
    marcador.dataset.dica = expr.visivel ? "Ocultar gráfico" : "Mostrar gráfico";
    marcador.setAttribute("aria-label", `${expr.visivel ? "Ocultar" : "Mostrar"} ${expr.nome}`);
    marcador.addEventListener("click", () => expressoes.alternarVisibilidade(expr.id));

    const corpo = el("div", "linha-corpo");
    const formula = el("div", "formula");
    formula.tabIndex = 0;
    formula.setAttribute("role", "button");
    formula.setAttribute("aria-label", `Editar ${textoDaExpressao(expr)}`);
    renderizar(formula, latexDaExpressao(expr), textoDaExpressao(expr));
    formula.addEventListener("click", () => this.editar(expr.id));
    formula.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); this.editar(expr.id); } });
    corpo.append(formula);

    const mensagem = expr.erro || expr.aviso;
    if (mensagem) {
      const m = el("div", expr.erro ? "linha-msg linha-msg-erro" : "linha-msg");
      m.textContent = mensagem;
      if (expr.dim === 3 && estado.modo === "2d" && !expr.erro) {
        const b = el("button", "botao-texto");
        b.type = "button";
        b.textContent = "Abrir em 3D";
        b.addEventListener("click", () => document.querySelector('[data-modo="3d"]').click());
        m.append(" ", b);
      }
      corpo.append(m);
    }

    const acoes = el("div", "linha-acoes");
    acoes.append(
      this.botao("pencil", "Editar", () => this.editar(expr.id)),
      this.botao("trash-2", "Excluir", () => removerExpressao(expr.id)),
      this.botao("ellipsis-vertical", "Mais opções", (e) => this.abrirMenu(expr.id, e.currentTarget), true),
    );

    li.append(marcador, corpo, acoes);
    this.sincronizarMarcador(li, expr);
    return li;
  }

  botao(nomeIcone, rotulo, aoClicar, abreMenu = false) {
    const b = el("button", "botao-icone botao-pequeno", { type: "button", "aria-label": rotulo });
    b.dataset.dica = rotulo;
    if (abreMenu) { b.dataset.abreMenu = "true"; b.setAttribute("aria-haspopup", "menu"); }
    b.innerHTML = icone(nomeIcone, 15);
    b.addEventListener("click", aoClicar);
    return b;
  }


  editar(id) {
    const expr = buscar(id);
    const li = this.linha(id);
    if (!expr || !li) return;
    if (this.editando && this.editando !== id) this.atualizarLinha(this.editando);
    this.fecharMenu();
    this.editando = id;

    const corpo = li.querySelector(".linha-corpo");
    corpo.replaceChildren();
    const campo = el("div", "campo campo-compacto");
    const input = el("input", "campo-texto", { type: "text", spellcheck: "false", autocapitalize: "off", "aria-label": `Editar ${expr.nome}` });
    input.value = textoDaExpressao(expr);
    const ok = el("button", "campo-botao", { type: "button", "aria-label": "Confirmar edição" });
    ok.innerHTML = icone("check", 15);
    ok.dataset.dica = "Confirmar (Enter)";
    campo.append(input, ok);
    const msg = el("div", "linha-msg linha-msg-erro");
    msg.hidden = true;
    corpo.append(campo, msg);
    li.querySelector(".linha-acoes").hidden = true;

    const terminar = () => { this.editando = null; li.querySelector(".linha-acoes").hidden = false; this.atualizarLinha(id); };
    const confirmar = async () => {
      if (input.value.trim() === textoDaExpressao(expr)) { terminar(); return; }
      const r = await expressoes.editar(id, input.value);
      if (r.ok) { this.editando = null; this.entrada.focus(); return; }
      msg.textContent = r.erro;
      msg.hidden = false;
      campo.dataset.invalido = "true";
      input.focus();
    };
    input.addEventListener("input", () => { msg.hidden = true; delete campo.dataset.invalido; });
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter") { e.preventDefault(); confirmar(); }
      if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); terminar(); this.entrada.focus(); }
    });
    ok.addEventListener("click", confirmar);
    input.focus();
    input.select();
  }


  abrirMenu(id, ancora) {
    const aberto = this.menu && this.menu.dataset.id === id;
    this.fecharMenu();
    if (aberto) return;
    const expr = buscar(id);
    if (!expr) return;

    const menu = el("div", "menu", { role: "menu", "aria-label": `Opções de ${expr.nome}` });
    menu.dataset.id = id;

    const renome = el("form", "menu-nome");
    const rotulo = el("label");
    rotulo.textContent = "Nome";
    const inputNome = el("input", "campo-texto", { type: "text", maxlength: "8", value: expr.nome, spellcheck: "false", autocapitalize: "off" });
    rotulo.append(inputNome);
    const erroNome = el("span", "erro");
    erroNome.hidden = true;
    renome.append(rotulo, erroNome);
    renome.addEventListener("submit", (e) => {
      e.preventDefault();
      const r = expressoes.renomear(id, inputNome.value);
      if (r.ok) this.fecharMenu();
      else { erroNome.textContent = r.erro; erroNome.hidden = false; }
    });
    inputNome.addEventListener("blur", () => { if (inputNome.value !== expr.nome && menu.isConnected) renome.requestSubmit(); });

    const cores = el("div", "menu-cores", { role: "group", "aria-label": "Cor" });
    PALETA.forEach(({ nome, valor }) => {
      const b = el("button", "amostra", { type: "button", "aria-label": nome, "aria-pressed": String(valor.toLowerCase() === expr.cor.toLowerCase()) });
      b.style.setProperty("--cor", valor);
      b.dataset.dica = nome;
      b.addEventListener("click", () => { expressoes.mudarEstilo(id, { cor: valor }); this.fecharMenu(); });
      cores.append(b);
    });
    const livre = el("label", "amostra amostra-livre", { "aria-label": "Outra cor" });
    livre.dataset.dica = "Outra cor";
    const seletor = el("input", "", { type: "color", value: expr.cor });
    seletor.addEventListener("change", () => { expressoes.mudarEstilo(id, { cor: seletor.value }); this.fecharMenu(); });
    livre.append(seletor);
    cores.append(livre);

    const segmentos = (rotuloGrupo, chave, opcoes) => {
      const grupo = el("div", "menu-seg");
      const t = el("span", "menu-rotulo");
      t.textContent = rotuloGrupo;
      const caixa = el("div", "segmentado segmentado-pequeno", { role: "group", "aria-label": rotuloGrupo });
      opcoes.forEach(([valor, texto]) => {
        const b = el("button", "", { type: "button", "aria-pressed": String(expr[chave] === valor) });
        b.textContent = texto;
        b.addEventListener("click", () => { expressoes.mudarEstilo(id, { [chave]: valor }); this.fecharMenu(); });
        caixa.append(b);
      });
      grupo.append(t, caixa);
      return grupo;
    };

    const item = (nomeIcone, texto, fn, perigo = false) => {
      const b = el("button", perigo ? "menu-item menu-perigo" : "menu-item", { type: "button", role: "menuitem" });
      b.innerHTML = `${icone(nomeIcone, 15)}<span></span>`;
      b.lastChild.textContent = texto;
      b.addEventListener("click", () => { this.fecharMenu(); fn(); });
      return b;
    };

    menu.append(
      renome,
      cores,
      segmentos("Espessura", "espessura", [[1.5, "Fina"], [2.5, "Média"], [4, "Grossa"]]),
      ...(expr.dim === 2 ? [segmentos("Traço", "traco", [["solid", "Sólido"], ["dash", "Tracejado"], ["dot", "Pontilhado"]])] : []),
      el("hr"),
      item(expr.visivel ? "eye-off" : "eye", expr.visivel ? "Ocultar" : "Mostrar", () => expressoes.alternarVisibilidade(id)),
      item("copy", "Duplicar", () => expressoes.duplicar(id)),
      item("trash-2", "Excluir", () => removerExpressao(id), true),
    );

    document.body.append(menu);
    const r = ancora.getBoundingClientRect();
    const largura = menu.offsetWidth;
    const altura = menu.offsetHeight;
    const esquerda = Math.max(8, Math.min(window.innerWidth - largura - 8, r.right - largura));
    const abaixo = r.bottom + 4 + altura <= window.innerHeight - 8;
    menu.style.left = `${esquerda}px`;
    menu.style.top = `${abaixo ? r.bottom + 4 : Math.max(8, r.top - altura - 4)}px`;
    this.menu = menu;
    this.ancoraMenu = ancora;
    menu.querySelector("button")?.focus({ preventScroll: true });
    menu.addEventListener("keydown", (e) => this.teclasMenu(e));
  }

  teclasMenu(e) {
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    const itens = [...this.menu.querySelectorAll("button, input")];
    const i = itens.indexOf(document.activeElement);
    const prox = itens[(i + (e.key === "ArrowDown" ? 1 : -1) + itens.length) % itens.length];
    prox?.focus();
    e.preventDefault();
  }

  fecharMenu() {
    if (!this.menu) return;
    const ancora = this.ancoraMenu;
    this.menu.remove();
    this.menu = null;
    if (ancora && ancora.isConnected && document.activeElement === document.body) ancora.focus({ preventScroll: true });
  }


  trocarAba(aba) {
    this.aba = aba;
    $("aba-exemplos").setAttribute("aria-selected", String(aba === "exemplos"));
    $("aba-historico").setAttribute("aria-selected", String(aba === "historico"));
    this.desenharChips();
  }

  desenharChips() {
    const caixa = $("chips");
    caixa.replaceChildren();
    $("btn-limpar-hist").hidden = this.aba !== "historico" || lerHistorico().length === 0;
    if (this.aba === "exemplos") {
      EXEMPLOS.forEach(([nome, texto, rotulo]) => {
        const b = el("button", "chip", { type: "button" });
        b.textContent = rotulo;
        b.dataset.dica = `${nome}: adicionar ${texto}`;
        b.setAttribute("aria-label", `Adicionar exemplo ${nome}: ${texto}`);
        b.addEventListener("click", async () => {
          const r = await expressoes.criar(texto);
          this.aviso(r.ok ? `${r.expr.nome} adicionada` : r.erro);
        });
        caixa.append(b);
      });
      return;
    }
    const historico = lerHistorico();
    if (!historico.length) {
      const p = el("p", "chips-vazio");
      p.textContent = "As expressões que você adicionar aparecerão aqui.";
      caixa.append(p);
      return;
    }
    historico.forEach((texto) => {
      const b = el("button", "chip chip-codigo", { type: "button" });
      b.textContent = texto;
      b.dataset.dica = "Usar no campo de entrada";
      b.addEventListener("click", () => { this.entrada.value = texto; this.limparErro(); this.entrada.focus(); this.agendarPrevia(); });
      caixa.append(b);
    });
  }

  abrirGaveta() {
    document.getElementById("app").dataset.gaveta = "aberta";
    $("btn-gaveta").setAttribute("aria-expanded", "true");
  }
}
