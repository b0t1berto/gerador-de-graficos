export function iniciarDicas() {
  const dica = document.createElement("div");
  dica.className = "dica";
  dica.setAttribute("role", "tooltip");
  dica.hidden = true;
  document.body.append(dica);
  let alvo = null;
  let atraso = null;

  const esconder = () => {
    clearTimeout(atraso);
    dica.hidden = true;
    alvo = null;
  };

  const mostrar = (el) => {
    if (!el.isConnected) return;
    dica.textContent = el.dataset.dica;
    dica.hidden = false;
    const r = el.getBoundingClientRect();
    const w = dica.offsetWidth;
    const h = dica.offsetHeight;
    const esquerda = Math.max(6, Math.min(window.innerWidth - w - 6, r.left + r.width / 2 - w / 2));
    const cabeAbaixo = r.bottom + 6 + h < window.innerHeight - 4;
    dica.style.left = `${esquerda}px`;
    dica.style.top = `${cabeAbaixo ? r.bottom + 6 : r.top - h - 6}px`;
  };

  const entrar = (e, atrasoMs) => {
    const el = e.target.closest?.("[data-dica]");
    if (!el || el === alvo) return;
    esconder();
    alvo = el;
    atraso = setTimeout(() => mostrar(el), atrasoMs);
  };

  document.addEventListener("pointerover", (e) => { if (e.pointerType !== "touch") entrar(e, 450); });
  document.addEventListener("focusin", (e) => { if (e.target.matches?.(":focus-visible")) entrar(e, 150); });
  document.addEventListener("pointerout", (e) => { if (alvo && !alvo.contains(e.relatedTarget)) esconder(); });
  document.addEventListener("focusout", esconder);
  document.addEventListener("pointerdown", esconder);
  document.addEventListener("keydown", esconder);
  document.addEventListener("scroll", esconder, true);
}

export function criarAviso(elemento) {
  let t = null;
  return (texto) => {
    elemento.textContent = texto;
    elemento.dataset.visivel = "true";
    clearTimeout(t);
    t = setTimeout(() => { elemento.dataset.visivel = "false"; }, 2200);
  };
}
