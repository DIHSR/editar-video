// Barras ou linha com os valores falados
MODELO = () => {
  const n = d.itens.length, mx = Math.max(...d.itens.map((i) => i.valor), 1e-9), alt = 300, lw = 600 / n, top = d.itens.reduce((m, i, k) => (i.valor > d.itens[m].valor ? k : m), 0);
  const y = (v) => alt - Math.max(6, (v / mx) * (alt - 46)), cx = (k) => 40 + lw * k + lw / 2, casas = d.itens.some((i) => i.valor % 1) ? 1 : 0;
  const pts = d.itens.map((i, k) => `${cx(k)} ${y(i.valor)}`), linha = d.forma === "linha";
  const comp = d.itens.map((i, k) => (k ? Math.hypot(lw, y(i.valor) - y(d.itens[k - 1].valor)) : 0)), total = comp.reduce((a, b) => a + b, 0) || 1, ult = d.itens[n - 1].t;
  const corpo = linha
    ? `<path id="ar" d="M${pts.join("L")}L${cx(n - 1)} ${alt}L${cx(0)} ${alt}Z" fill="url(#gg)"/><path id="ln" d="M${pts.join("L")}" stroke="${C.neon}" stroke-width="7" stroke-linejoin="round" stroke-linecap="round" pathLength="100" stroke-dasharray="100" fill="none"/>${pts.map((p, k) => `<circle class="pt" cx="${p.split(" ")[0]}" cy="${p.split(" ")[1]}" r="${k === n - 1 ? 14 : 8}" fill="${k === n - 1 ? C.destaque : "#fff"}"/>`).join("")}`
    : d.itens.map((i, k) => `<rect x="${cx(k) - Math.min(38, lw * .34)}" y="46" width="${Math.min(76, lw * .68)}" height="${alt - 46}" fill="${C.linha}" opacity=".1"/><rect class="ba" id="ba${k}" x="${cx(k) - Math.min(38, lw * .34)}" y="${y(i.valor)}" width="${Math.min(76, lw * .68)}" height="${alt - y(i.valor)}" fill="${k === top ? C.neon : C.vivo}"/>`).join("");
  painel(`<div id="gx" style="position:relative;height:${d.titulo ? 560 : 480}px"><div class="f vidro corte"></div><div class="a fio" style="left:0;top:34px;height:110px"></div>
${d.titulo ? `<div class="a nw" data-cabe style="left:40px;top:28px;width:600px;font-size:54px">${txt(d.titulo)}</div>` : ""}
<svg class="a" id="sv" style="left:0;top:${d.titulo ? 128 : 54}px;overflow:visible" width="680" height="${alt + 10}"><defs><linearGradient id="gg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${C.vivo}" stop-opacity=".75"/><stop offset="1" stop-color="${C.vivo}" stop-opacity="0"/></linearGradient></defs><g stroke="${C.linha}" stroke-opacity=".28" stroke-width="2"><path d="M30 ${alt}H650M30 ${alt * .66}H650M30 ${alt * .33}H650"/></g>${corpo}</svg>
${d.itens.map((i, k) => `<div class="a nw vl" id="v${k}" style="left:${cx(k) - lw / 2}px;width:${lw}px;text-align:center;top:${(d.titulo ? 128 : 54) + y(i.valor) - (linha ? 62 : 50)}px;font-size:${n > 5 ? 32 : 40}px">0</div><div class="a nw dados" data-cabe style="left:${cx(k) - lw / 2 + 3}px;width:${lw - 6}px;text-align:center;top:${(d.titulo ? 128 : 54) + alt + 20}px;font-size:26px;color:${C.apoio}">${txt(i.rotulo)}</div>`).join("")}</div>`);
  tl.from("#gx", { x: S * 200, opacity: 0, rotateY: -S * 26, transformPerspective: 1400, duration: .6, ease: "expo.out" }, .02);
  d.itens.forEach((i, k) => {
    const t = i.t, o = { v: 0 }, e = document.getElementById("v" + k);
    tl.from(e, { opacity: 0, duration: .2 }, t);
    tl.to(o, { v: i.valor, duration: .7, ease: "power2.out", onUpdate: () => { e.textContent = nbr(o.v, casas) + (d.unidade || ""); } }, t);
  });
  if (linha) {
    tl.set("#ln", { strokeDashoffset: 100 }, 0); let soma = 0;
    d.itens.forEach((i, k) => {
      if (k) { soma += comp[k]; tl.to("#ln", { strokeDashoffset: 100 * (1 - soma / total), duration: Math.min(.5, Math.max(.16, i.t - d.itens[k - 1].t)), ease: "power1.inOut" }, i.t - .1); }
      tl.from(document.querySelectorAll(".pt")[k], { scale: 0, transformOrigin: "50% 50%", duration: .3, ease: "back.out(3)" }, i.t + (k ? .3 : 0));
    });
    tl.from("#ar", { opacity: 0, duration: .6 }, ult + .35);
    tl.fromTo(".pt:last-of-type", { scale: 1 }, { scale: 1.35, transformOrigin: "50% 50%", duration: .5, yoyo: true, repeat: Math.max(1, Math.floor((D - ult) / .5) - 1), ease: "sine.inOut", immediateRender: false }, ult + .8);
  } else {
    d.itens.forEach((i, k) => tl.from(`#ba${k}`, { scaleY: 0, transformOrigin: "50% 100%", duration: .7, ease: "back.out(1.25)" }, i.t));
    tl.fromTo(`#ba${top}`, { opacity: 1 }, { opacity: .8, duration: .7, yoyo: true, repeat: Math.max(1, Math.floor((D - ult) / .7) - 1), ease: "sine.inOut", immediateRender: false }, ult + .8);
  }
};
