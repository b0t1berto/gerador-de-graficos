function valor(texto) {
  const t = texto.trim();
  if (t.startsWith("[")) {
    return [...t.matchAll(/"((?:[^"\\]|\\.)*)"/g)].map((m) => m[1]);
  }
  const m = t.match(/^"((?:[^"\\]|\\.)*)"/);
  if (m) return m[1];
  throw new Error(`Valor TOML não suportado: ${t}`);
}

function chave(texto) {
  const t = texto.trim();
  return t.startsWith('"') ? t.slice(1, -1) : t;
}

export function lerToml(texto) {
  const raiz = {};
  let atual = raiz;
  for (const bruta of texto.split(/\r?\n/)) {
    const linha = bruta.replace(/^\s*#.*$/, "").trim();
    if (!linha) continue;
    const secao = linha.match(/^\[([A-Za-z0-9_.-]+)\]$/);
    if (secao) {
      atual = raiz[secao[1]] = raiz[secao[1]] || {};
      continue;
    }
    const igual = linha.indexOf("=", linha.startsWith('"') ? linha.indexOf('"', 1) : 0);
    if (igual < 0) throw new Error(`Linha TOML inválida: ${linha}`);
    atual[chave(linha.slice(0, igual))] = valor(linha.slice(igual + 1));
  }
  return raiz;
}
