let worker = null;
let proximoId = 1;
const pendentes = new Map();
let situacao = "iniciando";
const ouvintes = new Set();
let resolverPronto;
let rejeitarPronto;
const pronto = new Promise((ok, falha) => { resolverPronto = ok; rejeitarPronto = falha; });
pronto.catch(() => {});

function notificar(evento) {
  ouvintes.forEach((fn) => fn(evento));
}

export function aoMudar(fn) {
  ouvintes.add(fn);
  return () => ouvintes.delete(fn);
}

export function estado() {
  return situacao;
}

export function iniciar() {
  if (worker) return pronto;
  try {
    worker = new Worker(new URL("./worker.js", import.meta.url), { type: "module" });
  } catch (erro) {
    situacao = "falha";
    notificar({ tipo: "falha", erro: String(erro) });
    rejeitarPronto(erro);
    return pronto;
  }
  worker.onmessage = ({ data }) => {
    if (data.tipo === "progresso") {
      notificar(data);
    } else if (data.tipo === "pronto") {
      situacao = "pronto";
      notificar(data);
      resolverPronto();
    } else if (data.tipo === "falha") {
      situacao = "falha";
      notificar(data);
      rejeitarPronto(new Error(data.erro));
      pendentes.forEach(({ ok }) => ok({ ok: false, erro: "O mecanismo matemático não pôde ser carregado." }));
      pendentes.clear();
    } else if (data.tipo === "resposta") {
      const p = pendentes.get(data.id);
      if (p) {
        pendentes.delete(data.id);
        p.ok(data.resultado);
      }
    }
  };
  worker.onerror = (e) => {
    situacao = "falha";
    notificar({ tipo: "falha", erro: e.message || "Erro no worker" });
    rejeitarPronto(new Error(e.message));
  };
  return pronto;
}

function chamar(funcao, ...args) {
  if (!worker) iniciar();
  if (situacao === "falha") {
    return Promise.resolve({ ok: false, erro: "O mecanismo matemático não pôde ser carregado." });
  }
  return new Promise((ok) => {
    const id = proximoId++;
    pendentes.set(id, { ok });
    worker.postMessage({ id, funcao, args });
  });
}

export const analisar = (texto) => chamar("analisar", texto);
export const validarJanela = (xmin, xmax, ymin, ymax) => chamar("validar_janela", xmin, xmax, ymin, ymax);
export const curva = (texto, xmin, xmax, pontos, escalaY) => chamar("curva", texto, xmin, xmax, pontos, escalaY);
export const superficie = (texto, xmin, xmax, ymin, ymax, pontos) => chamar("superficie", texto, xmin, xmax, ymin, ymax, pontos);
