// Medidor circular de 0 a 100
MODELO = () => {
  let tq = "";
  for (let i = 0; i <= 40; i++) { const a = (135 + i * 6.75) * Math.PI / 180, r1 = 214, r2 = i % 10 ? 226 : 236; tq += `<path d="M${250 + r1 * Math.cos(a)} ${250 + r1 * Math.sin(a)}L${250 + r2 * Math.cos(a)} ${250 + r2 * Math.sin(a)}" stroke="${C.apoio}" stroke-width="3" opacity="${i % 10 ? .4 : .9}"/>`; }
  const arco = (r) => { const p = (g) => `${250 + r * Math.cos(g * Math.PI / 180)} ${250 + r * Math.sin(g * Math.PI / 180)}`; return `M${p(135)}A${r} ${r} 0 1 1 ${p(45)}`; };
  painel(`<div id="mx" style="position:relative;height:${d.rotulo ? 610 : 530}px"><div class="f vidro corte"></div><svg class="a" style="left:90px;top:26px;overflow:visible" width="500" height="500" fill="none">${tq}<path d="${arco(182)}" stroke="${C.linha}" stroke-opacity=".25" stroke-width="34"/><path id="ar" d="${arco(182)}" stroke="${C.neon}" stroke-width="34" pathLength="100" stroke-dasharray="100 200"/>
<g id="pt"><circle cx="${250 + 182 * Math.cos(135 * Math.PI / 180)}" cy="${250 + 182 * Math.sin(135 * Math.PI / 180)}" r="15" fill="${C.destaque}"/></g></svg>
<div class="a nw" style="left:0;width:680px;top:190px;text-align:center;font-size:170px;line-height:1"><span id="v">${nbr(d.valor)}</span><span style="font-size:.5em;color:${C.neon}">%</span></div>
${d.rotulo ? `<div class="a nw" data-cabe style="left:40px;width:600px;top:508px;text-align:center;font-size:44px;font-weight:600">${txt(d.rotulo)}</div>` : ""}</div>`);
  const dur = Math.min(1.7, D - d.t - .6);
  tl.from("#mx", { x: S * 200, opacity: 0, rotateY: -S * 26, transformPerspective: 1400, duration: .6, ease: "expo.out" }, 0);
  tl.fromTo("#ar", { strokeDashoffset: 100 }, { strokeDashoffset: 100 - d.valor, duration: dur, ease: "power2.out" }, d.t);
  tl.fromTo("#pt", { rotate: 0 }, { rotate: 270 * d.valor / 100, svgOrigin: "250 250", duration: dur, ease: "power2.out" }, d.t);
  conta("#v", d.valor, d.t, dur);
  tl.fromTo("#pt circle", { attr: { r: 15 } }, { attr: { r: 21 }, duration: .5, yoyo: true, repeat: Math.max(1, Math.floor((D - d.t - dur) / .5)), ease: "sine.inOut" }, d.t + dur);
};
