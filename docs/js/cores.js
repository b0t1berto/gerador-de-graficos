export const PALETA = [
  { nome: "Azul", valor: "#2563EB" },
  { nome: "Vermelho", valor: "#DC5555" },
  { nome: "Verde", valor: "#16A36A" },
  { nome: "Roxo", valor: "#8B5CF6" },
  { nome: "Laranja", valor: "#E58A32" },
  { nome: "Ciano", valor: "#0891B2" },
  { nome: "Rosa", valor: "#D6409F" },
  { nome: "Grafite", valor: "#4B5563" },
];

export function proximaCor(emUso) {
  const usadas = emUso.map((c) => c.toLowerCase());
  const livre = PALETA.find((c) => !usadas.includes(c.valor.toLowerCase()));
  return (livre || PALETA[emUso.length % PALETA.length]).valor;
}

export function clarear(hex, fracao) {
  const n = parseInt(hex.slice(1), 16);
  const canal = (v) => Math.round(v + (255 - v) * fracao);
  const r = canal((n >> 16) & 255);
  const g = canal((n >> 8) & 255);
  const b = canal(n & 255);
  return `rgb(${r}, ${g}, ${b})`;
}
