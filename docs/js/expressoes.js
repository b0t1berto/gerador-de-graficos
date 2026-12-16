import * as motor from "./motor.js";
import { adicionarExpressao, atualizarExpressao, buscar, estado, nomeEmUso, proximoNome } from "./estado.js";
import { proximaCor } from "./cores.js";
import { registrarHistorico } from "./persistencia.js";

const NOME_VALIDO = /^[a-z][a-z0-9]{0,7}$/;

function conflito(nome) {
  return `O nome "${nome}" já está em uso.`;
}

export async function criar(texto) {
  const a = await motor.analisar(texto);
  if (!a.ok) return { ok: false, erro: a.erro };
  if (a.nome && nomeEmUso(a.nome)) return { ok: false, erro: conflito(a.nome) };
  const expr = adicionarExpressao({ nome: a.nome, corpo: a.corpo, latex: a.latex, dim: a.dimensao, vars: a.variaveis });
  registrarHistorico(texto);
  return { ok: true, expr };
}

export async function editar(id, texto) {
  const atual = buscar(id);
  if (!atual) return { ok: false, erro: "Expressão não encontrada." };
  const a = await motor.analisar(texto);
  if (!a.ok) return { ok: false, erro: a.erro };
  const nome = a.nome || atual.nome;
  if (nomeEmUso(nome, id)) return { ok: false, erro: conflito(nome) };
  atualizarExpressao(id, { nome, corpo: a.corpo, latex: a.latex, dim: a.dimensao, vars: a.variaveis, aviso: null, erro: null }, "editar");
  registrarHistorico(texto);
  return { ok: true };
}

export function renomear(id, nomeDigitado) {
  const nome = nomeDigitado.trim().toLowerCase();
  if (!NOME_VALIDO.test(nome)) return { ok: false, erro: "Use letras e números, começando por letra (até 8 caracteres)." };
  if (nomeEmUso(nome, id)) return { ok: false, erro: conflito(nome) };
  atualizarExpressao(id, { nome }, "renomear");
  return { ok: true };
}

export function duplicar(id) {
  const e = buscar(id);
  if (!e) return null;
  return adicionarExpressao({ nome: proximoNome(), corpo: e.corpo, latex: e.latex, dim: e.dim, vars: e.vars });
}

export function alternarVisibilidade(id) {
  const e = buscar(id);
  if (e) atualizarExpressao(id, { visivel: !e.visivel }, "visibilidade");
}

export function mudarEstilo(id, mudancas) {
  atualizarExpressao(id, mudancas, "estilo");
}

export const corSugerida = () => proximaCor(estado.expressoes.map((e) => e.cor));
