import { proximaCor } from "./cores.js";
import { lerSessao, salvarSessao } from "./persistencia.js";

export const JANELA_INICIAL = Object.freeze({ xmin: -10, xmax: 10, ymin: -10, ymax: 10 });
const NOMES_AUTOMATICOS = ["f", "g", "h", "p", "q", "r", "s", "t", "u", "v", "w"];

export const estado = {
  modo: "2d",
  expressoes: [],
  janela: { ...JANELA_INICIAL },
  grade: true,
  eixos: true,
  proporcao: true,
  pontos: 3000,
  tema: "claro",
  painelAberto: true,
  painelLargura: 336,
  foco: false,
};

const ouvintes = new Set();
let contador = 1;

export function assinar(fn) {
  ouvintes.add(fn);
  return () => ouvintes.delete(fn);
}

let agendado = null;
export function emitir(tipo, dados = {}) {
  ouvintes.forEach((fn) => fn(tipo, dados));
  clearTimeout(agendado);
  agendado = setTimeout(salvar, 250);
}

export const buscar = (id) => estado.expressoes.find((e) => e.id === id);

export function nomeEmUso(nome, ignorarId = null) {
  return estado.expressoes.some((e) => e.nome === nome && e.id !== ignorarId);
}

export function proximoNome() {
  const livre = NOMES_AUTOMATICOS.find((n) => !nomeEmUso(n));
  if (livre) return livre;
  let i = 1;
  while (nomeEmUso(`f${i}`)) i += 1;
  return `f${i}`;
}

export function adicionarExpressao(dados) {
  const expr = {
    id: `e${Date.now().toString(36)}${contador++}`,
    nome: dados.nome || proximoNome(),
    corpo: dados.corpo,
    latex: dados.latex,
    dim: dados.dim,
    vars: dados.vars,
    cor: proximaCor(estado.expressoes.map((e) => e.cor)),
    visivel: true,
    espessura: 2.5,
    traco: "solid",
  };
  estado.expressoes.push(expr);
  emitir("expressoes", { acao: "adicionar", id: expr.id });
  return expr;
}

export function atualizarExpressao(id, mudancas, acao = "editar") {
  const expr = buscar(id);
  if (!expr) return null;
  Object.assign(expr, mudancas);
  emitir("expressoes", { acao, id });
  return expr;
}

export function removerExpressao(id) {
  const i = estado.expressoes.findIndex((e) => e.id === id);
  if (i < 0) return;
  estado.expressoes.splice(i, 1);
  emitir("expressoes", { acao: "remover", id });
}

export function definir(chave, valor, tipo = "vista") {
  estado[chave] = valor;
  emitir(tipo, { chave });
}

export function definirJanela(janela, origem = "usuario") {
  estado.janela = { ...janela };
  emitir("janela", { origem });
}

export function salvar() {
  salvarSessao({
    expressoes: estado.expressoes.map(({ id, nome, corpo, latex, dim, vars, cor, visivel, espessura, traco }) =>
      ({ id, nome, corpo, latex, dim, vars, cor, visivel, espessura, traco })),
    modo: estado.modo,
    grade: estado.grade,
    eixos: estado.eixos,
    proporcao: estado.proporcao,
    pontos: estado.pontos,
    tema: estado.tema,
    painelAberto: estado.painelAberto,
    painelLargura: estado.painelLargura,
  });
}

export function restaurar() {
  const s = lerSessao();
  if (!s || typeof s !== "object") return;
  if (s.modo === "2d" || s.modo === "3d") estado.modo = s.modo;
  for (const k of ["grade", "eixos", "proporcao", "painelAberto"]) {
    if (typeof s[k] === "boolean") estado[k] = s[k];
  }
  if (Number.isFinite(s.pontos)) estado.pontos = Math.min(5000, Math.max(500, s.pontos));
  if (Number.isFinite(s.painelLargura)) estado.painelLargura = Math.min(560, Math.max(260, s.painelLargura));
  if (s.tema === "claro" || s.tema === "escuro") estado.tema = s.tema;
  if (Array.isArray(s.expressoes)) {
    for (const e of s.expressoes) {
      if (typeof e?.corpo === "string" && typeof e?.nome === "string" && /^#[0-9a-f]{6}$/i.test(e.cor)) {
        estado.expressoes.push({
          id: String(e.id || `e${contador++}`), nome: e.nome, corpo: e.corpo, latex: String(e.latex || e.corpo),
          dim: e.dim === 3 ? 3 : 2, vars: Array.isArray(e.vars) ? e.vars : ["x"], cor: e.cor,
          visivel: e.visivel !== false, espessura: [1.5, 2.5, 4].includes(e.espessura) ? e.espessura : 2.5,
          traco: ["solid", "dash", "dot"].includes(e.traco) ? e.traco : "solid",
        });
      }
    }
  }
}
