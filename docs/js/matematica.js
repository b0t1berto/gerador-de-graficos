export function katexDisponivel() {
  return typeof window.katex !== "undefined";
}

export function renderizar(elemento, latex, textoAlternativo = latex) {
  if (katexDisponivel()) {
    try {
      window.katex.render(latex, elemento, { throwOnError: true, displayMode: false, output: "html" });
      return;
    } catch {
    }
  }
  elemento.textContent = textoAlternativo;
}

export function latexDaExpressao(expr) {
  const args = expr.vars && expr.vars.length === 2 ? "x, y" : "x";
  return `${expr.nome}(${args}) = \\displaystyle ${expr.latex}`;
}

export function textoDaExpressao(expr) {
  const args = expr.vars && expr.vars.length === 2 ? "x, y" : "x";
  return `${expr.nome}(${args}) = ${expr.corpo}`;
}
