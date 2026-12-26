// Tela final com logo ou nome
MODELO = () => {
  const cy = EM_PE ? 760 : 380, R = 190, ini = (d.nome || "").split(" ").filter(Boolean).slice(0, 2).map((p) => p[0].toUpperCase()).join("");
  let tq = "";
  for (let i = 0; i < 60; i++) { const a = i * 6 * Math.PI / 180, r = R + 30, q = r + (i % 5 ? 10 : 22); tq += `<path d="M${300 + r * Math.cos(a)} ${300 + r * Math.sin(a)}L${300 + q * Math.cos(a)} ${300 + q * Math.sin(a)}" stroke="${C.apoio}" stroke-width="3" opacity="${i % 5 ? .35 : .9}"/>`; }
  cheia(`<svg class="a" style="left:${W / 2 - 300}px;top:${cy - 300}px;overflow:visible" width="600" height="600" fill="none"><circle cx="300" cy="300" r="${R}" fill="${C.fundo2}"/><circle id="an" cx="300" cy="300" r="${R}" stroke="${C.neon}" stroke-width="10" pathLength="100" stroke-dasharray="100" transform="rotate(-90 300 300)"/><g id="tk">${tq}</g><g id="or"><circle cx="300" cy="${300 - R - 62}" r="9" fill="${C.destaque}"/></g></svg>
<div class="a" id="lg" style="left:${W / 2 - 130}px;top:${cy - 130}px;width:260px;height:260px;display:flex;align-items:center;justify-content:center">${d.logo ? `<img src="logo" style="width:100%;height:100%;object-fit:contain">` : ini ? `<span style="font-size:190px;line-height:1">${txt(ini)}</span>` : ic("play", 150, C.texto, 4)}</div>
<div class="a" id="tx" data-cabe="260" style="left:${W * .08}px;width:${W * .84}px;top:${cy + 300}px;text-align:center;font-size:${EM_PE ? 118 : 132}px;line-height:1.05">${letras(d.texto)}</div>
${d.linha ? `<div class="a nw" id="li" data-cabe style="left:${W * .1}px;width:${W * .8}px;top:${cy + (EM_PE ? 580 : 470)}px;text-align:center;font-size:50px;font-weight:600;color:${C.apoio}">${txt(d.linha)}</div>` : ""}`);
  tl.from("#an", { strokeDashoffset: 100, duration: .9, ease: "power2.inOut" }, .05);
  tl.from("#lg", { scale: .3, opacity: 0, duration: .6, ease: "back.out(1.6)" }, .2);
  tl.fromTo("#tk", { rotate: 0, svgOrigin: "300 300" }, { rotate: 90, svgOrigin: "300 300", duration: D, ease: "none" }, 0);
  tl.fromTo("#or", { rotate: 0, svgOrigin: "300 300" }, { rotate: 420, svgOrigin: "300 300", duration: D, ease: "power1.inOut" }, 0);
  tl.from("#tx .lt", { y: 80, opacity: 0, rotateX: -70, transformPerspective: 800, duration: .45, stagger: .022, ease: "back.out(1.4)" }, .35);
  tl.from("#li", { y: 40, opacity: 0, duration: .45, ease: "power3.out" }, .8);
};
