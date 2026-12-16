import { iniciarDialogos, sincronizarJanela } from "./dialogos.js";
import { assinar, atualizarExpressao, definir, emitir, estado, JANELA_INICIAL, restaurar } from "./estado.js";
import { Grafico } from "./grafico.js";
import { aplicarIcones, icone } from "./icones.js";
import * as motor from "./motor.js";
import { Painel } from "./painel.js";
import { criarAviso, iniciarDicas } from "./ui.js";

const $ = (id) => document.getElementById(id);
const app = $("app");
const aviso = criarAviso($("toast"));
let janela2d = null;

restaurar();
aplicarIcones();
iniciarDicas();


function mostrarStatus(texto) {
  $("status-texto").textContent = texto;
  $("status").hidden = false;
}

function mostrarFalha(titulo, texto) {
  $("status").hidden = true;
  $("falha-titulo").textContent = titulo;
  $("falha-texto").textContent = texto;
  $("falha").hidden = false;
}

$("falha-repetir").addEventListener("click", () => location.reload());

motor.aoMudar((e) => {
  if (e.tipo === "progresso") mostrarStatus(`${e.detalhe}…`);
  else if (e.tipo === "pronto") $("status").hidden = true;
  else if (e.tipo === "falha") {
    mostrarFalha("O mecanismo matemático não carregou",
      "O GraphLab baixa o Python (Pyodide, NumPy e SymPy) na primeira abertura. Verifique sua conexão e tente novamente.");
  }
});


const grafico = new Grafico($("grafico"), {
  aoMudarVisao: (v) => sincronizarJanela(v),
  aoResultado: (id, { erro, aviso: texto }) => atualizarExpressao(id, { erro, aviso: texto }, "aviso"),
  aoFalhar: (texto) => mostrarFalha("Não foi possível exibir o gráfico", texto),
});

new ResizeObserver(() => grafico.redimensionar()).observe($("grafico"));


const painel = new Painel({ aviso });
painel.iniciar();


function aplicarTema() {
  document.documentElement.dataset.tema = estado.tema;
  const botao = $("btn-tema");
  botao.innerHTML = icone(estado.tema === "escuro" ? "sun" : "moon", 18);
}

function aplicarLayout() {
  app.dataset.painel = estado.painelAberto ? "aberto" : "recolhido";
  app.dataset.foco = String(estado.foco);
  app.style.setProperty("--largura-painel", `${estado.painelLargura}px`);
  $("ft-painel").hidden = estado.painelAberto || estado.foco;
  $("ft-sair-foco").hidden = !estado.foco;
  grafico.redimensionar();
}

function sincronizarBarra() {
  const em3d = estado.modo === "3d";
  document.querySelectorAll("[data-modo]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.modo === estado.modo)));
  $("ft-grade").setAttribute("aria-pressed", String(estado.grade));
  $("ft-eixos").setAttribute("aria-pressed", String(estado.eixos));
  $("ft-proporcao").setAttribute("aria-pressed", String(estado.proporcao));
  $("ft-proporcao").hidden = em3d;
  $("ft-mover").setAttribute("aria-pressed", String(grafico.arrastar));
  $("ft-mover").dataset.dica = em3d ? "Girar (desligado: mover)" : "Mover plano (desligado: zoom por seleção)";
  $("ft-mover").setAttribute("aria-label", em3d ? "Girar a superfície" : "Mover plano");
  $("ft-ajustar").dataset.dica = em3d ? "Restaurar câmera" : "Ajustar aos gráficos";
  $("ft-inicio").hidden = em3d;
  $("ft-ajustar").setAttribute("aria-label", em3d ? "Restaurar câmera" : "Ajustar aos gráficos");
  app.dataset.modo = estado.modo;
}

function janelaSimetrica(j) {
  const m = Math.max(Math.abs(j.xmin), Math.abs(j.xmax), Math.abs(j.ymin), Math.abs(j.ymax), 1);
  const base = 10 ** Math.floor(Math.log10(m));
  const passo = [1, 2, 5, 10].map((f) => f * base).find((v) => v >= m);
  return { xmin: -passo, xmax: passo, ymin: -passo, ymax: passo };
}

function trocarModo(modo) {
  if (modo === estado.modo) return;
  if (modo === "3d") {
    janela2d = { ...estado.janela };
    estado.janela = janelaSimetrica(estado.janela);
  } else if (janela2d) {
    estado.janela = janela2d;
  }
  definir("modo", modo, "modo");
}

assinar((tipo, dados) => {
  if (tipo === "expressoes") {
    if (dados.acao !== "aviso") grafico.atualizar();
  } else if (tipo === "modo") {
    sincronizarBarra();
    grafico.atualizar();
  } else if (tipo === "vista") {
    sincronizarBarra();
    if (dados.chave === "pontos") grafico.atualizar();
    else grafico.aplicarAparencia();
  } else if (tipo === "tema") {
    aplicarTema();
    grafico.aplicarAparencia();
  } else if (tipo === "layout") {
    aplicarLayout();
  }
});


document.querySelectorAll("[data-modo]").forEach((b) => b.addEventListener("click", () => trocarModo(b.dataset.modo)));
$("btn-tema").addEventListener("click", () => definir("tema", estado.tema === "escuro" ? "claro" : "escuro", "tema"));
$("btn-foco").addEventListener("click", () => definir("foco", true, "layout"));
$("ft-sair-foco").addEventListener("click", () => definir("foco", false, "layout"));
$("btn-recolher").addEventListener("click", () => definir("painelAberto", false, "layout"));
$("ft-painel").addEventListener("click", () => { definir("painelAberto", true, "layout"); $("entrada").focus(); });

$("btn-gaveta").addEventListener("click", () => {
  const aberta = app.dataset.gaveta !== "fechada";
  app.dataset.gaveta = aberta ? "fechada" : "aberta";
  $("btn-gaveta").setAttribute("aria-expanded", String(!aberta));
  grafico.redimensionar();
});


$("ft-mais").addEventListener("click", () => grafico.zoom(0.8));
$("ft-menos").addEventListener("click", () => grafico.zoom(1.25));
$("ft-mover").addEventListener("click", () => { grafico.alternarArrastar(); sincronizarBarra(); });
$("ft-inicio").addEventListener("click", () => grafico.inicio());
$("ft-ajustar").addEventListener("click", async () => {
  if (estado.modo === "2d" && estado.proporcao) {
    estado.proporcao = false;
    sincronizarBarra();
    emitir("barra");
    await grafico.aplicarAparencia();
  }
  await grafico.ajustar();
});
$("ft-grade").addEventListener("click", () => definir("grade", !estado.grade));
$("ft-eixos").addEventListener("click", () => definir("eixos", !estado.eixos));
$("ft-proporcao").addEventListener("click", () => definir("proporcao", !estado.proporcao));
$("ft-capturar").addEventListener("click", () => grafico.capturar());

const areaGrafico = $("grafico-area");
function alternarTelaCheia() {
  if (document.fullscreenElement) { document.exitFullscreen(); return; }
  if (areaGrafico.classList.contains("pseudo-tela-cheia")) {
    areaGrafico.classList.remove("pseudo-tela-cheia");
    atualizarIconeTelaCheia();
    grafico.redimensionar();
    return;
  }
  const pseudo = () => { areaGrafico.classList.add("pseudo-tela-cheia"); atualizarIconeTelaCheia(); grafico.redimensionar(); };
  if (areaGrafico.requestFullscreen) areaGrafico.requestFullscreen().catch(pseudo);
  else pseudo();
}
function atualizarIconeTelaCheia() {
  const ativa = Boolean(document.fullscreenElement) || areaGrafico.classList.contains("pseudo-tela-cheia");
  $("ft-tela-cheia").innerHTML = icone(ativa ? "minimize" : "expand", 16);
  $("ft-tela-cheia").dataset.dica = ativa ? "Sair da tela cheia" : "Tela cheia";
}
$("ft-tela-cheia").addEventListener("click", alternarTelaCheia);
document.addEventListener("fullscreenchange", () => { atualizarIconeTelaCheia(); grafico.redimensionar(); });


iniciarDialogos({
  aplicarJanela: (j) => grafico.definirIntervalo(j),
  aoMudarProporcao: (valor) => definir("proporcao", valor),
});


const divisor = $("divisor");
divisor.addEventListener("pointerdown", (e) => {
  divisor.setPointerCapture(e.pointerId);
  divisor.dataset.ativo = "true";
  const inicioX = e.clientX;
  const larguraInicial = estado.painelLargura;
  const mover = (ev) => {
    estado.painelLargura = Math.min(560, Math.max(260, larguraInicial + ev.clientX - inicioX));
    app.style.setProperty("--largura-painel", `${estado.painelLargura}px`);
  };
  const soltar = () => {
    divisor.dataset.ativo = "false";
    divisor.removeEventListener("pointermove", mover);
    divisor.removeEventListener("pointerup", soltar);
    divisor.removeEventListener("pointercancel", soltar);
    emitir("barra");
    grafico.redimensionar();
  };
  divisor.addEventListener("pointermove", mover);
  divisor.addEventListener("pointerup", soltar);
  divisor.addEventListener("pointercancel", soltar);
});
divisor.addEventListener("keydown", (e) => {
  if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
  estado.painelLargura = Math.min(560, Math.max(260, estado.painelLargura + (e.key === "ArrowRight" ? 16 : -16)));
  aplicarLayout();
  emitir("barra");
});


document.addEventListener("keydown", (e) => {
  const digitando = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName) || document.activeElement?.isContentEditable;
  if (e.key === "/" && !digitando && !e.ctrlKey && !e.metaKey) {
    e.preventDefault();
    definir("painelAberto", true, "layout");
    if (estado.foco) definir("foco", false, "layout");
    $("entrada").focus();
  } else if (e.key === "Escape" && estado.foco && !document.querySelector("dialog[open]")) {
    definir("foco", false, "layout");
  }
});


aplicarTema();
aplicarLayout();
sincronizarBarra();
atualizarIconeTelaCheia();

motor.iniciar();
if (!window.Plotly) {
  mostrarFalha("Não foi possível carregar a biblioteca de gráficos",
    "O Plotly.js não pôde ser baixado. Verifique sua conexão e tente novamente.");
} else {
  mostrarStatus("Preparando o gráfico…");
  grafico.atualizar().then(() => { if (motor.estado() !== "pronto") mostrarStatus("Carregando o mecanismo matemático…"); });
}

window.__graphlab = { estado, grafico, JANELA_INICIAL };
