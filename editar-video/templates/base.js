// Peças comuns dos modelos. Os dados chegam em CENA; cada modelo preenche MODELO(d, tl).
const { W, H, D, zona, lado, cores: C, dados: d } = CENA;
const EM_PE = H > W;
const palco = document.getElementById("palco");
const tl = gsap.timeline({ paused: true });
const S = lado === "esquerda" ? -1 : 1;          // de que lado da tela o painel entra
const txt = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const nbr = (v, casas = 0) => Number(v).toLocaleString("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas });

const ICO = {
  tesoura: '<circle cx="16" cy="17" r="8"/><circle cx="16" cy="47" r="8"/><path d="M23 22L54 46M23 42L54 18"/>',
  alvo: '<circle cx="32" cy="32" r="24"/><circle cx="32" cy="32" r="12"/><circle cx="32" cy="32" r="2"/>',
  balao: '<path d="M8 10h48v34H30L18 56V44H8z"/><path d="M20 22h24M20 32h16"/>',
  calendario: '<path d="M8 14h48v42H8zM8 26h48M20 8v12M44 8v12"/><path d="M20 38h6M36 38h8M20 47h6"/>',
  camera: '<path d="M6 18h12l5-8h18l5 8h12v36H6z"/><circle cx="32" cy="35" r="11"/>',
  carrinho: '<path d="M4 10h9l8 30h27l8-22H16"/><circle cx="25" cy="51" r="4"/><circle cx="45" cy="51" r="4"/>',
  casa: '<path d="M6 32L32 9l26 23M13 27v28h38V27"/><path d="M26 55V38h12v17"/>',
  check: '<path d="M10 34l15 15 29-34"/>',
  coracao: '<path d="M32 55C12 41 7 32 7 23a12.500 12.500 0 0 1 25-4 12.500 12.500 0 0 1 25 4c0 9-5 18-25 32z"/>',
  dinheiro: '<circle cx="32" cy="32" r="25"/><path d="M41 22c-3-4-16-5-17 2-1 9 17 6 16 16-1 7-15 6-18 1M32 13v38"/>',
  doc: '<path d="M14 6h24l12 12v40H14z"/><path d="M38 6v12h12M23 30h18M23 40h18M23 49h11"/>',
  engrenagem: '<circle cx="32" cy="32" r="9"/><path d="M32 6v10M32 48v10M6 32h10M48 32h10M13.600 13.600l7 7M43.400 43.400l7 7M50.400 13.600l-7 7M20.600 43.400l-7 7"/>',
  escudo: '<path d="M32 6l22 8v16c0 14-9 23-22 28C19 53 10 44 10 30V14z"/><path d="M22 32l8 8 13-15"/>',
  estrela: '<path d="M32 7l7.600 16.400 17.900 2.200-13.200 12.300 3.400 17.700L32 46.900 16.300 55.600l3.400-17.700L6.500 25.600l17.900-2.200z"/>',
  foguete: '<path d="M32 6c11 8 14 20 11 34H21C18 26 21 14 32 6z"/><circle cx="32" cy="25" r="5"/><path d="M21 34l-9 10 9 2M43 34l9 10-9 2M28 46l4 12 4-12"/>',
  grafico: '<path d="M8 8v48h48"/><path d="M19 46V34M31 46V24M43 46V14"/>',
  ideia: '<path d="M22 42c-6-4-9-9-9-15a19 19 0 0 1 38 0c0 6-3 11-9 15v6H22z"/><path d="M24 56h16"/>',
  link: '<path d="M27 37l10-10M23 29l-7 7a10 10 0 0 0 14 14l7-7M41 35l7-7a10 10 0 0 0-14-14l-7 7"/>',
  lupa: '<circle cx="27" cy="27" r="18"/><path d="M40 40l17 17"/>',
  microfone: '<rect x="23" y="6" width="18" height="32" rx="9"/><path d="M12 30a20 20 0 0 0 40 0M32 50v8M22 58h20"/>',
  pasta: '<path d="M6 14h20l6 7h26v33H6z"/><path d="M6 28h52"/>',
  peca: '<path d="M8 20h14c-3-9 4-12 8-12s11 3 8 12h14v14c9-3 12 4 12 0M8 20v36h44V34"/>',
  pessoa: '<circle cx="32" cy="20" r="12"/><path d="M9 57c0-14 10-20 23-20s23 6 23 20"/>',
  pessoas: '<circle cx="24" cy="22" r="10"/><path d="M5 54c0-12 8-17 19-17s19 5 19 17M41 13a10 10 0 0 1 0 18M48 38c7 2 11 7 11 16"/>',
  play: '<path d="M16 9l38 23-38 23z"/>',
  presente: '<path d="M8 24h48v11H8zM13 35v21h38V35M32 24v32"/><path d="M32 24c-6-1-14-3-14-10 0-8 12-6 14 10 2-16 14-18 14-10 0 7-8 9-14 10z"/>',
  raio: '<path d="M36 5L13 37h16l-3 22 24-33H33z"/>',
  relogio: '<circle cx="32" cy="32" r="25"/><path d="M32 17v16l11 7"/>',
  sino: '<path d="M14 46c5-5 4-12 5-20a13 13 0 0 1 26 0c1 8 0 15 5 20zM27 52a5 5 0 0 0 10 0M32 13V7"/>',
  som: '<path d="M8 25h11l14-12v38L19 39H8zM42 23a13 13 0 0 1 0 18M49 15a24 24 0 0 1 0 34"/>',
  tela: '<path d="M6 11h52v34H6zM22 56h20M32 45v11"/>',
  telefone: '<rect x="18" y="5" width="28" height="54" rx="5"/><path d="M28 51h8"/>',
  varinha: '<path d="M10 54l30-30M44 6v12M38 12h12M54 24v8M50 28h8M24 8v8M20 12h8"/>',
  x: '<path d="M14 14l36 36M50 14L14 50"/>',
  like: '<path d="M20 28L31 7c6 0 8 5 7 10l-2 9h15c4 0 6 3 5 7l-5 18c-1 3-3 5-6 5H20zM20 28H8v28h12"/>',
  inscrever: '<path d="M6 13h52v38H6z"/><path d="M27 24l13 8-13 8z"/>',
  comentar: '<path d="M8 10h48v34H30L18 56V44H8z"/><path d="M20 27h1M32 27h1M44 27h1"/>',
  compartilhar: '<circle cx="15" cy="32" r="8"/><circle cx="48" cy="14" r="8"/><circle cx="48" cy="50" r="8"/><path d="M22 28l19-10M22 36l19 10"/>',
  seguir: '<circle cx="26" cy="20" r="12"/><path d="M5 57c0-14 9-20 21-20 6 0 11 1 15 4M50 40v18M41 49h18"/>',
  salvar: '<path d="M15 7h34v50L32 43 15 57z"/>',
};
const ic = (n, t = 64, cor = C.neon, e = 4) => `<svg class="icone" width="${t}" height="${t}" viewBox="0 0 64 64" fill="none" stroke="${cor}" stroke-width="${e}" stroke-linecap="round" stroke-linejoin="round">${ICO[n] || ICO.estrela}</svg>`;

// Diminui a letra até caber: texto nunca sai cortado
function cabe(raiz) {
  raiz.querySelectorAll("[data-cabe]").forEach((e) => {
    let f = parseFloat(getComputedStyle(e).fontSize);
    const alto = parseFloat(e.dataset.cabe) || 1e9;
    while (f > 18 && (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > alto)) { f -= 1; e.style.fontSize = f + "px"; }
  });
}
// Coloca o bloco de 680 px na área livre que a câmera deixou
function painel(html, alturaMax = 720, larg = 680) {
  palco.innerHTML = `<div class="f" id="tudo"><div id="lado">${html}</div></div>`;
  const e = document.getElementById("lado");
  cabe(e);
  const h = Math.min(alturaMax, e.scrollHeight), k = Math.min(zona.w / larg, zona.h / h, EM_PE ? 1.34 : 1.06);
  e.style.width = larg + "px";
  const x = EM_PE ? zona.x + (zona.w - larg * k) / 2 : lado === "direita" ? zona.x + zona.w - larg * k : zona.x;
  e.style.left = x + "px"; e.style.top = zona.y + (zona.h - h * k) / 2 + "px"; e.style.height = h + "px";
  gsap.set(e, { scale: k });
  // flutua devagar: nada fica parado, e sai para o lado no fim
  tl.fromTo(e, { y: 8 }, { y: -10, duration: D, ease: "sine.inOut" }, 0);
  if (d.fica) return e;   // é o fim do vídeo: não sai
  if (EM_PE) tl.to("#tudo", { y: 160, opacity: 0, duration: .34, ease: "power3.in" }, D - .36);
  else tl.to("#tudo", { x: S * 300, opacity: 0, duration: .34, ease: "power3.in" }, D - .36);
  return e;
}
// Fundo das telas cheias: grade em perspectiva, luz e poeira em movimento
function cheia(html) {
  let po = "", r = 7;
  const al = () => (r = (r * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 46; i++) { const t = 2 + al() * 4; po += `<i class="a po" style="left:${al() * W}px;top:${al() * H}px;width:${t}px;height:${t}px;border-radius:50%;background:${al() > .5 ? C.neon : C.linha};opacity:${(.25 + al() * .5).toFixed(2)}"></i>`; }
  palco.innerHTML = `<div class="f" style="background:radial-gradient(circle at 50% 42%, ${C.fundo2} 0%, ${C.vidro} 45%, ${C.fundo} 100%)"></div>
<div class="f" style="perspective:900px;-webkit-mask-image:linear-gradient(transparent 40%,#000 85%)"><div id="chao" class="a" style="left:-60%;width:220%;top:46%;height:120%;transform:rotateX(66deg);background-image:linear-gradient(${C.linha}55 2px,transparent 2px),linear-gradient(90deg,${C.linha}55 2px,transparent 2px);background-size:110px 110px"></div></div>
<div class="a" id="luzf" style="left:${W * .5 - 620}px;top:${H * .4 - 620}px;width:1240px;height:1240px;border-radius:50%;background:radial-gradient(circle, ${C.principal}66, transparent 66%)"></div><div class="f" id="poeira">${po}</div><div class="f" id="cam">${html}</div>`;
  cabe(palco);
  tl.fromTo("#chao", { backgroundPositionY: 0 }, { backgroundPositionY: 110 * Math.max(1, Math.round(D * .8)), duration: D, ease: "none" }, 0);
  tl.fromTo("#luzf", { x: -140, scale: .92 }, { x: 140, scale: 1.12, duration: D, ease: "sine.inOut" }, 0);
  tl.fromTo("#poeira", { y: 30 }, { y: -60, duration: D, ease: "none" }, 0);
  tl.fromTo("#cam", { scale: 1 }, { scale: 1.05, duration: D, ease: "none" }, 0);
}
function conta(sel, ate, t, dur, casas = 0, de = 0) {
  const o = { v: de }, e = document.querySelector(sel);
  e.textContent = nbr(de, casas);
  tl.to(o, { v: ate, duration: dur, ease: "power2.out", onUpdate: () => { e.textContent = nbr(o.v, casas); } }, t);
}
const letras = (s, cl = "lt") => txt(s).split(" ").map((p) => `<span style="display:inline-block;white-space:nowrap">${[...p.replace(/&amp;/g, "\u0001").replace(/&lt;/g, "\u0002").replace(/&gt;/g, "\u0003").replace(/&quot;/g, "\u0004")].map((x) => `<span class="${cl}" style="display:inline-block">${({ "\u0001": "&amp;", "\u0002": "&lt;", "\u0003": "&gt;", "\u0004": "&quot;" }[x]) || x}</span>`).join("")}</span>`).join(" ");
let MODELO = null;
function montar() {
  window.__timelines = window.__timelines || {};
  Promise.all(['700 80px "Forte"', '600 80px "Forte"', '400 80px "Forte"', '500 40px "Dados"'].map((f) => document.fonts.load(f, "Ação 123"))).then(() => {
    MODELO();
    tl.set({}, {}, D);
    window.__timelines["root"] = tl;
  });
}
