import * as motor from "./motor.js";
import { JANELA_INICIAL, definir, estado } from "./estado.js";

const $ = (id) => document.getElementById(id);
const CAMPOS = { xmin: "j-xmin", xmax: "j-xmax", ymin: "j-ymin", ymax: "j-ymax" };

const formatar = (v) => String(Number(Number(v).toPrecision(6)));
const lerNumero = (texto) => (texto.trim() === "" ? NaN : Number(texto.trim().replace(",", ".")));

export function preencherJanela(janela = estado.janela) {
  for (const [chave, id] of Object.entries(CAMPOS)) $(id).value = formatar(janela[chave]);
}

export function iniciarDialogos({ aplicarJanela, aoMudarProporcao }) {
  const config = $("dlg-config");
  const ajuda = $("dlg-ajuda");
  const erro = $("j-erro");

  const abrir = (dialogo) => {
    if (!dialogo.open) dialogo.showModal();
  };

  $("btn-config").addEventListener("click", () => {
    preencherJanela();
    erro.hidden = true;
    $("c-pontos").value = String(estado.pontos);
    $("c-proporcao").checked = estado.proporcao;
    abrir(config);
  });
  $("btn-ajuda").addEventListener("click", () => abrir(ajuda));

  for (const d of [config, ajuda]) {
    d.addEventListener("click", (e) => { if (e.target === d) d.close(); });
  }

  $("form-janela").addEventListener("submit", async (e) => {
    e.preventDefault();
    const [xmin, xmax, ymin, ymax] = Object.values(CAMPOS).map((id) => lerNumero($(id).value));
    if (![xmin, xmax, ymin, ymax].every(Number.isFinite)) {
      erro.textContent = "Os limites devem ser números reais.";
      erro.hidden = false;
      return;
    }
    const r = await motor.validarJanela(xmin, xmax, ymin, ymax);
    if (!r.ok) { erro.textContent = r.erro; erro.hidden = false; return; }
    erro.hidden = true;
    const [a, b, c, d] = r.limites;
    await aplicarJanela({ xmin: a, xmax: b, ymin: c, ymax: d });
    preencherJanela();
  });

  $("j-restaurar").addEventListener("click", async () => {
    erro.hidden = true;
    await aplicarJanela({ ...JANELA_INICIAL });
    preencherJanela();
  });

  $("c-pontos").addEventListener("change", (e) => definir("pontos", Number(e.target.value)));
  $("c-proporcao").addEventListener("change", (e) => aoMudarProporcao(e.target.checked));
}

export function sincronizarJanela(janela) {
  if ($("dlg-config").open && !$("form-janela").contains(document.activeElement)) preencherJanela(janela);
}
