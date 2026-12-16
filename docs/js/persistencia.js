const CHAVE_SESSAO = "graphlab:sessao:v1";
const CHAVE_HISTORICO = "graphlab:historico:v1";
const MAX_HISTORICO = 24;

function ler(chave, padrao) {
  try {
    const bruto = localStorage.getItem(chave);
    return bruto ? JSON.parse(bruto) : padrao;
  } catch {
    return padrao;
  }
}

function escrever(chave, valor) {
  try {
    localStorage.setItem(chave, JSON.stringify(valor));
  } catch {
  }
}

export const lerSessao = () => ler(CHAVE_SESSAO, null);
export const salvarSessao = (dados) => escrever(CHAVE_SESSAO, dados);

export function lerHistorico() {
  const h = ler(CHAVE_HISTORICO, []);
  return Array.isArray(h) ? h.filter((t) => typeof t === "string") : [];
}

export function registrarHistorico(texto) {
  const limpo = texto.trim();
  if (!limpo) return lerHistorico();
  const lista = [limpo, ...lerHistorico().filter((t) => t !== limpo)].slice(0, MAX_HISTORICO);
  escrever(CHAVE_HISTORICO, lista);
  return lista;
}

export function limparHistorico() {
  escrever(CHAVE_HISTORICO, []);
  return [];
}
