import * as motor from "./motor.js";
import { clarear } from "./cores.js";
import { estado, definirJanela, JANELA_INICIAL } from "./estado.js";

const LIMITE_ABSOLUTO = 1e6;
const PONTOS_3D = 80;
const FAMILIA = '"Inter", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif';

function css(nome) {
  return getComputedStyle(document.documentElement).getPropertyValue(nome).trim();
}

function paleta() {
  return {
    fundo: css("--grafico-fundo"),
    grade: css("--grafico-grade"),
    gradeFina: css("--grafico-grade-fina"),
    eixo: css("--grafico-eixo"),
    texto: css("--texto"),
    textoSec: css("--texto-sec"),
    superficie: css("--superficie"),
    borda: css("--borda-forte"),
  };
}

const limitar = (v) => Math.max(-LIMITE_ABSOLUTO, Math.min(LIMITE_ABSOLUTO, v));

export class Grafico {
  constructor(elemento, { aoMudarVisao, aoResultado, aoFalhar }) {
    this.gd = elemento;
    this.aoMudarVisao = aoMudarVisao;
    this.aoResultado = aoResultado;
    this.aoFalhar = aoFalhar;
    this.cache2d = new Map();
    this.cache3d = new Map();
    this.avisos = new Map();
    this.criado = false;
    this.modoCriado = null;
    this.ocupado = false;
    this.refazer = false;
    this.arrastar = true;
    this.temporizador = null;
  }


  get plotly() {
    return window.Plotly;
  }

  visao() {
    const l = this.gd._fullLayout;
    if (!l || !l.xaxis || !l.yaxis) return { ...estado.janela };
    return { xmin: l.xaxis.range[0], xmax: l.xaxis.range[1], ymin: l.yaxis.range[0], ymax: l.yaxis.range[1] };
  }


  layout2d() {
    const p = paleta();
    const ligado = estado.eixos;
    const eixo = (range) => ({
      range,
      showgrid: estado.grade,
      gridcolor: p.grade,
      gridwidth: 1,
      minor: { showgrid: estado.grade, gridcolor: p.gradeFina, gridwidth: 1 },
      zeroline: ligado,
      zerolinecolor: p.eixo,
      zerolinewidth: 1.6,
      showline: false,
      showticklabels: ligado,
      ticks: "",
      tickfont: { size: 11, color: p.textoSec, family: FAMILIA },
      exponentformat: "power",
      automargin: true,
      showspikes: true,
      spikemode: "across",
      spikethickness: 1,
      spikecolor: p.textoSec,
      spikedash: "dot",
      spikesnap: "cursor",
      fixedrange: false,
    });
    const j = estado.janela;
    const layout = {
      paper_bgcolor: p.fundo,
      plot_bgcolor: p.fundo,
      margin: { l: 8, r: 14, t: 14, b: 8 },
      font: { family: FAMILIA, color: p.texto },
      xaxis: eixo([j.xmin, j.xmax]),
      yaxis: eixo([j.ymin, j.ymax]),
      showlegend: false,
      hovermode: "closest",
      hoverdistance: 22,
      dragmode: this.arrastar ? "pan" : "zoom",
      uirevision: "fixa",
      hoverlabel: { bgcolor: p.superficie, bordercolor: p.borda, font: { family: FAMILIA, size: 12, color: p.texto }, align: "left" },
      annotations: ligado
        ? [{ x: 0, y: 0, xref: "x", yref: "y", text: "0", showarrow: false, xanchor: "right", yanchor: "top",
             xshift: -4, yshift: -3, font: { size: 11, color: p.textoSec, family: FAMILIA } }]
        : [],
    };
    layout.yaxis.scaleanchor = estado.proporcao ? "x" : undefined;
    layout.yaxis.scaleratio = 1;
    layout.yaxis.constrain = "range";
    return layout;
  }

  layout3d(zRange) {
    const p = paleta();
    const j = estado.janela;
    const eixo = (titulo, range) => ({
      title: { text: titulo, font: { size: 12, color: p.textoSec } },
      range,
      showgrid: estado.grade,
      gridcolor: p.grade,
      zeroline: estado.eixos,
      zerolinecolor: p.eixo,
      showline: false,
      showbackground: false,
      showticklabels: estado.eixos,
      visible: true,
      tickfont: { size: 10, color: p.textoSec },
      color: p.textoSec,
    });
    return {
      paper_bgcolor: p.fundo,
      margin: { l: 0, r: 0, t: 0, b: 0 },
      font: { family: FAMILIA, color: p.texto },
      showlegend: false,
      uirevision: "fixa3d",
      hoverlabel: { bgcolor: p.superficie, bordercolor: p.borda, font: { family: FAMILIA, size: 12, color: p.texto } },
      scene: {
        bgcolor: p.fundo,
        dragmode: this.arrastar ? "turntable" : "pan",
        aspectmode: "manual",
        aspectratio: { x: 1, y: 1, z: 0.7 },
        camera: { eye: { x: 1.55, y: 1.55, z: 1.0 } },
        xaxis: eixo("x", [j.xmin, j.xmax]),
        yaxis: eixo("y", [j.ymin, j.ymax]),
        zaxis: eixo("z", zRange),
      },
    };
  }

  config() {
    return { scrollZoom: true, displayModeBar: false, doubleClick: false, displaylogo: false, showTips: false, responsive: false };
  }


  necessitaCalculo(c, expr, v) {
    if (!c || c.corpo !== expr.corpo || c.pontos !== estado.pontos) return true;
    const largura = v.xmax - v.xmin;
    const altura = v.ymax - v.ymin;
    const foraDaJanela = v.xmin < c.x0 || v.xmax > c.x1;
    const resolucaoRuim = largura < c.largura / 4 || largura > c.largura * 1.8;
    const escalaMudou = altura > c.altura * 4 || altura < c.altura / 4;
    return foraDaJanela || resolucaoRuim || escalaMudou;
  }

  async calcular2d(expr, v) {
    const largura = v.xmax - v.xmin;
    const x0 = limitar(v.xmin - largura);
    const x1 = limitar(v.xmax + largura);
    const altura = v.ymax - v.ymin;
    const r = await motor.curva(expr.corpo, x0, x1, estado.pontos, altura);
    if (!r.ok) {
      this.cache2d.delete(expr.id);
      this.relatar(expr.id, { erro: r.erro });
      return;
    }
    const aviso = r.vazio ? (r.avisos[0] || "Sem valores reais nesta região.") : null;
    this.cache2d.set(expr.id, { corpo: expr.corpo, pontos: estado.pontos, x0, x1, largura, altura, x: r.x, y: r.y, aviso });
  }

  relatar(id, info) {
    const chave = JSON.stringify(info);
    if (this.avisos.get(id) === chave) return;
    this.avisos.set(id, chave);
    this.aoResultado(id, { erro: info.erro || null, aviso: info.aviso || null });
  }

  traco2d(expr) {
    const c = this.cache2d.get(expr.id);
    return {
      type: "scatter",
      mode: "lines",
      x: c.x,
      y: c.y,
      name: expr.nome,
      meta: expr.id,
      connectgaps: false,
      line: { color: expr.cor, width: expr.espessura, dash: expr.traco, shape: "linear", simplify: false },
      hoverlabel: { bordercolor: expr.cor },
      hovertemplate: `<b>${expr.nome}(x)</b><br>x = %{x:.5g}<br>y = %{y:.5g}<extra></extra>`,
    };
  }

  async atualizar2d() {
    const ids = new Set(estado.expressoes.map((e) => e.id));
    for (const id of [...this.cache2d.keys()]) if (!ids.has(id)) { this.cache2d.delete(id); this.avisos.delete(id); }

    const v = this.visao();
    const visiveis = [];
    for (const expr of estado.expressoes) {
      if (expr.dim === 3) { this.relatar(expr.id, { aviso: "Expressão com x e y: use a visualização 3D." }); continue; }
      if (!expr.visivel) continue;
      if (this.necessitaCalculo(this.cache2d.get(expr.id), expr, v)) await this.calcular2d(expr, v);
      const c = this.cache2d.get(expr.id);
      if (c) { this.relatar(expr.id, { aviso: c.aviso }); visiveis.push(expr); }
    }
    await this.desenhar2d(visiveis.map((e) => this.traco2d(e)));
  }

  async desenhar2d(tracos) {
    if (!this.plotly) return;
    const layout = this.layout2d();
    if (!this.criado || this.modoCriado !== "2d") {
      await this.plotly.newPlot(this.gd, tracos, layout, this.config());
      this.modoCriado = "2d";
      this.criado = true;
      this.ligarEventos();
    } else {
      await this.plotly.react(this.gd, tracos, layout, this.config());
    }
  }


  async atualizar3d() {
    const j = estado.janela;
    const chave = `${j.xmin},${j.xmax},${j.ymin},${j.ymax},${PONTOS_3D}`;
    const ids = new Set(estado.expressoes.map((e) => e.id));
    for (const id of [...this.cache3d.keys()]) if (!ids.has(id)) { this.cache3d.delete(id); this.avisos.delete(id); }

    const superficies = [];
    for (const expr of estado.expressoes) {
      if (!expr.visivel) continue;
      let c = this.cache3d.get(expr.id);
      if (!c || c.corpo !== expr.corpo || c.chave !== chave) {
        const r = await motor.superficie(expr.corpo, j.xmin, j.xmax, j.ymin, j.ymax, PONTOS_3D);
        if (!r.ok) { this.cache3d.delete(expr.id); this.relatar(expr.id, { erro: r.erro }); continue; }
        c = { corpo: expr.corpo, chave, x: r.x, y: r.y, z: r.z,
              aviso: r.vazio ? (r.avisos[0] || "Sem valores reais nesta região.") : null };
        this.cache3d.set(expr.id, c);
      }
      this.relatar(expr.id, { aviso: c.aviso });
      superficies.push([expr, c]);
    }
    await this.desenhar3d(superficies);
  }

  faixaZ(superficies) {
    const amostra = [];
    for (const [, c] of superficies) {
      for (const linha of c.z) for (const v of linha) if (Number.isFinite(v)) amostra.push(v);
    }
    if (!amostra.length) return [-1, 1];
    amostra.sort((a, b) => a - b);
    const q = (f) => amostra[Math.min(amostra.length - 1, Math.floor(f * (amostra.length - 1)))];
    let lo = q(0.01);
    let hi = q(0.99);
    if (hi - lo < 1e-9) { lo -= 1; hi += 1; }
    const folga = (hi - lo) * 0.08;
    return [lo - folga, hi + folga];
  }

  async desenhar3d(superficies) {
    if (!this.plotly) return;
    const tracos = superficies.map(([expr, c]) => ({
      type: "surface",
      x: c.x,
      y: c.y,
      z: c.z,
      name: expr.nome,
      meta: expr.id,
      showscale: false,
      opacity: 0.94,
      colorscale: [[0, clarear(expr.cor, 0.62)], [1, expr.cor]],
      lighting: { ambient: 0.8, diffuse: 0.6, specular: 0.15, roughness: 0.7 },
      contours: { z: { show: false } },
      hovertemplate: `<b>${expr.nome}(x, y)</b><br>x = %{x:.4g}<br>y = %{y:.4g}<br>z = %{z:.5g}<extra></extra>`,
    }));
    const layout = this.layout3d(this.faixaZ(superficies));
    if (!this.criado || this.modoCriado !== "3d") {
      await this.plotly.newPlot(this.gd, tracos, layout, this.config());
      this.modoCriado = "3d";
      this.criado = true;
    } else {
      await this.plotly.react(this.gd, tracos, layout, this.config());
    }
  }

  async atualizar() {
    if (!window.Plotly) { this.aoFalhar("Não foi possível carregar a biblioteca de gráficos."); return; }
    if (this.ocupado) { this.refazer = true; return; }
    this.ocupado = true;
    try {
      do {
        this.refazer = false;
        if (this.modoCriado && this.modoCriado !== estado.modo) {
          this.plotly.purge(this.gd);
          this.criado = false;
          this.modoCriado = null;
        }
        await (estado.modo === "2d" ? this.atualizar2d() : this.atualizar3d());
        if (estado.modo === "2d") this.publicarVisao();
      } while (this.refazer);
    } finally {
      this.ocupado = false;
    }
  }

  ligarEventos() {
    this.gd.on("plotly_relayout", (e) => {
      if (estado.modo !== "2d") return;
      if (!e || !Object.keys(e).some((k) => k.startsWith("xaxis") || k.startsWith("yaxis") || k === "autosize")) return;
      this.agendarAtualizacao();
    });
    this.gd.addEventListener("dblclick", () => this.inicio());
  }

  agendarAtualizacao() {
    clearTimeout(this.temporizador);
    this.temporizador = setTimeout(() => {
      this.publicarVisao();
      this.atualizar();
    }, 90);
  }

  publicarVisao() {
    if (estado.modo !== "2d") return;
    const v = this.visao();
    if (![v.xmin, v.xmax, v.ymin, v.ymax].every(Number.isFinite)) return;
    definirJanela(v, "grafico");
    this.aoMudarVisao?.(v);
  }

  redimensionar() {
    if (!this.criado || !this.plotly) return;
    cancelAnimationFrame(this.quadro);
    this.quadro = requestAnimationFrame(async () => {
      await this.plotly.Plots.resize(this.gd);
      this.agendarAtualizacao();
    });
  }


  async definirIntervalo(j) {
    estado.janela = { ...j };
    if (estado.modo === "3d") { await this.atualizar(); return; }
    if (!this.criado) { await this.atualizar(); return; }
    await this.plotly.relayout(this.gd, {
      "xaxis.range": [j.xmin, j.xmax],
      "yaxis.range": [j.ymin, j.ymax],
    });
  }

  inicio() {
    if (estado.modo === "3d") {
      this.plotly?.relayout(this.gd, { "scene.camera.eye": { x: 1.55, y: 1.55, z: 1.0 } });
      return;
    }
    return this.definirIntervalo({ ...JANELA_INICIAL });
  }

  zoom(fator) {
    if (!this.criado) return;
    if (estado.modo === "3d") {
      const eye = this.gd._fullLayout.scene.camera.eye;
      this.plotly.relayout(this.gd, { "scene.camera.eye": { x: eye.x * fator, y: eye.y * fator, z: eye.z * fator } });
      return;
    }
    const v = this.visao();
    const cx = (v.xmin + v.xmax) / 2;
    const cy = (v.ymin + v.ymax) / 2;
    const hx = ((v.xmax - v.xmin) / 2) * fator;
    const hy = ((v.ymax - v.ymin) / 2) * fator;
    this.plotly.relayout(this.gd, { "xaxis.range": [cx - hx, cx + hx], "yaxis.range": [cy - hy, cy + hy] });
  }

  async ajustar() {
    if (estado.modo === "3d") { this.inicio(); return; }
    const v = this.visao();
    const ys = [];
    for (const expr of estado.expressoes) {
      const c = expr.visivel && this.cache2d.get(expr.id);
      if (!c) continue;
      for (let i = 0; i < c.x.length; i++) {
        if (c.x[i] >= v.xmin && c.x[i] <= v.xmax && Number.isFinite(c.y[i])) ys.push(c.y[i]);
      }
    }
    if (!ys.length) return this.inicio();
    ys.sort((a, b) => a - b);
    const q = (f) => ys[Math.min(ys.length - 1, Math.floor(f * (ys.length - 1)))];
    let lo = Math.min(q(0.02), 0);
    let hi = Math.max(q(0.98), 0);
    if (hi - lo < 1e-6) { lo -= 1; hi += 1; }
    const folga = (hi - lo) * 0.12;
    await this.plotly.relayout(this.gd, { "yaxis.range": [lo - folga, hi + folga], "xaxis.range": [v.xmin, v.xmax] });
  }

  alternarArrastar() {
    this.arrastar = !this.arrastar;
    if (this.criado) {
      this.plotly.relayout(this.gd, estado.modo === "2d"
        ? { dragmode: this.arrastar ? "pan" : "zoom" }
        : { "scene.dragmode": this.arrastar ? "turntable" : "pan" });
    }
    return this.arrastar;
  }

  async aplicarAparencia() {
    if (!this.criado || !this.plotly) return;
    const layout = estado.modo === "2d" ? this.layout2d() : this.layout3d(this.gd._fullLayout.scene.zaxis.range);
    await this.plotly.react(this.gd, this.gd.data, layout, this.config());
    if (estado.modo === "2d") this.agendarAtualizacao();
  }

  async capturar() {
    if (!this.criado) return;
    await this.plotly.downloadImage(this.gd, { format: "png", filename: "graphlab-grafico", scale: 2 });
  }
}
