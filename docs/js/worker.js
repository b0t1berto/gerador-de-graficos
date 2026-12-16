import { lerToml } from "./toml-mini.js";

const FUNCOES = new Set(["analisar", "validar_janela", "curva", "superficie"]);
let ponte = null;

function aviso(etapa, detalhe) {
  self.postMessage({ tipo: "progresso", etapa, detalhe });
}

async function iniciar() {
  aviso("manifesto", "Lendo configuração");
  const config = lerToml(await (await fetch(new URL("../pyscript.toml", import.meta.url))).text());

  aviso("pyodide", "Carregando Python");
  const { loadPyodide } = await import(config.interpreter);
  const base = config.interpreter.slice(0, config.interpreter.lastIndexOf("/") + 1);
  const pyodide = await loadPyodide({ indexURL: base });

  aviso("pacotes", "Carregando NumPy e SymPy");
  await pyodide.loadPackage(config.packages);

  aviso("modulos", "Preparando o mecanismo matemático");
  const destino = "/home/pyodide/graphlab";
  pyodide.FS.mkdirTree(destino);
  for (const [origem, nome] of Object.entries(config.files)) {
    const resposta = await fetch(new URL(`../${origem}`, import.meta.url));
    if (!resposta.ok) throw new Error(`Falha ao carregar ${origem}`);
    pyodide.FS.writeFile(`${destino}/${nome.replace(/^\.\//, "")}`, await resposta.text());
  }
  pyodide.runPython(`import sys\nsys.path.insert(0, "${destino}")`);
  ponte = pyodide.pyimport("ponte");
}

function chamar(funcao, args) {
  if (!FUNCOES.has(funcao)) throw new Error(`Função não permitida: ${funcao}`);
  const proxy = ponte[funcao](...args);
  try {
    return proxy.toJs({ dict_converter: Object.fromEntries });
  } finally {
    proxy.destroy();
  }
}

const pronto = iniciar().then(
  () => self.postMessage({ tipo: "pronto" }),
  (erro) => {
    self.postMessage({ tipo: "falha", erro: String(erro && erro.message ? erro.message : erro) });
    throw erro;
  },
);

self.onmessage = async ({ data }) => {
  const { id, funcao, args } = data;
  try {
    await pronto;
    self.postMessage({ tipo: "resposta", id, resultado: chamar(funcao, args) });
  } catch (erro) {
    self.postMessage({ tipo: "resposta", id, resultado: { ok: false, erro: "Não foi possível calcular essa expressão." }, detalhe: String(erro) });
  }
};
