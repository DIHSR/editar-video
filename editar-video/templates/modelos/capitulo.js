// Abertura de capítulo: número gigante e anel dividido no total de capítulos
MODELO = () => {
  const n = d.numero || 1, tot = Math.max(d.total || 1, 1), R = EM_PE ? 330 : 318, cx = EM_PE ? W / 2 : 560, cy = EM_PE ? 690 : 540, gap = tot > 1 ? 5 : .01, P = (g, r) => `${450 + r * Math.cos(g * Math.PI / 180)} ${450 + r * Math.sin(g * Math.PI / 180)}`;
  let seg = "";
  for (let i = 0; i < tot; i++) { const a = -90 + i * 360 / tot + gap / 2, b = -90 + (i + 1) * 360 / tot - gap / 2 - .01; seg += `<path class="sg ${i < n ? "on" : ""}" d="M${P(a, R)}A${R} ${R} 0 ${b - a > 180 ? 1 : 0} 1 ${P(b, R)}" stroke="${i === n - 1 ? C.neon : i < n ? C.vivo : C.linha}" stroke-opacity="${i < n ? 1 : .28}" stroke-width="${i === n - 1 ? 22 : 14}" pathLength="100" stroke-dasharray="100"/>`; }
  let tq = "";
  for (let i = 0; i < 72; i++) tq += `<path d="M${P(i * 5, R + 34)}L${P(i * 5, R + (i % 6 ? 44 : 56))}" stroke="${C.apoio}" stroke-width="3" opacity="${i % 6 ? .3 : .8}"/>`;
  const tx = EM_PE ? "left:70px;width:940px;top:1130px;text-align:center" : "left:1000px;width:840px;top:372px";
  cheia(`<div class="f" id="cj"><svg class="a" style="left:${cx - 450}px;top:${cy - 450}px;overflow:visible" width="900" height="900" fill="none"><g id="tk">${tq}</g>${seg}<g id="or"><circle cx="450" cy="${450 - R - 72}" r="9" fill="${C.destaque}"/></g></svg>
<div class="a nw" id="nu" style="left:${cx - 450}px;width:900px;top:${cy - 235}px;text-align:center;font-size:420px;line-height:470px;text-shadow:0 0 90px ${C.principal}">${txt(d.numero ?? "")}</div>
<div class="a" style="${tx}">${tot > 1 ? `<div class="dados nw" id="ct" style="font-size:36px;color:${C.apoio};margin-bottom:14px">${n} de ${tot}</div>` : ""}<div id="tt" data-cabe="330" style="font-size:150px;line-height:1.03">${letras(d.titulo)}</div>${d.subtitulo ? `<div id="sb" data-cabe="120" style="font-size:52px;font-weight:600;color:${C.apoio};margin-top:20px">${txt(d.subtitulo)}</div>` : ""}</div></div>`);
  if (!EM_PE) {
    const larg = Math.max(...["tt", "sb"].map((i) => { const e = document.getElementById(i); if (!e) return 0; const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect().width / (palco.getBoundingClientRect().width / W || 1); }));
    document.getElementById("cj").style.left = Math.max(0, Math.min(260, (734 - larg) / 2)) + "px";
  }
  tl.from(".sg", { strokeDashoffset: 100, duration: .7, stagger: .05, ease: "power2.inOut" }, .02);
  tl.from("#nu", { scale: 2.3, opacity: 0, filter: "blur(16px)", duration: .5, ease: "power4.out" }, .05);
  tl.fromTo("#tk", { rotate: -40, svgOrigin: "450 450" }, { rotate: 40, svgOrigin: "450 450", duration: D, ease: "none" }, 0);
  tl.fromTo("#or", { rotate: 0, svgOrigin: "450 450" }, { rotate: 300, svgOrigin: "450 450", duration: D, ease: "power1.out" }, 0);
  tl.from("#ct", { x: 60, opacity: 0, duration: .35, ease: "power3.out" }, .2);
  tl.from("#tt .lt", { y: 90, rotateX: -80, transformPerspective: 800, opacity: 0, duration: .45, stagger: .022, ease: "back.out(1.5)" }, .22);
  tl.from("#sb", { y: 40, opacity: 0, duration: .4, ease: "power3.out" }, .5);
};
