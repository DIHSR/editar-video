// Linha do tempo que avança a cada passo falado
MODELO = () => {
  const n = d.itens.length, topo = d.titulo ? 1 : 0;
  let html = topo ? `<div class="a nw" id="tt" data-cabe style="left:${EM_PE ? 80 : 130}px;top:${EM_PE ? 210 : 130}px;width:${EM_PE ? 920 : 1660}px;font-size:92px">${txt(d.titulo)}</div>` : "";
  if (EM_PE) {
    const y0 = 420, dy = Math.min(230, 1180 / n);
    html += `<div class="a" style="left:158px;top:${y0 + 40}px;width:6px;height:${dy * (n - 1)}px;background:${C.linha};opacity:.3"></div><div class="a" id="pr" style="left:156px;top:${y0 + 40}px;width:10px;height:${dy * (n - 1)}px;background:${C.neon};box-shadow:0 0 20px ${C.neon};transform-origin:0 0"></div>`;
    html += d.itens.map((i, k) => `<div class="a no" id="n${k}" style="left:101px;top:${y0 - 20 + k * dy}px;width:120px;height:120px"><div class="f vidro corte" style="background:${C.fundo2}"></div><div class="f aceso corte lit" style="opacity:0"></div><div class="f nw" style="text-align:center;font-size:64px;line-height:120px">${k + 1}</div></div><div class="a nw et" id="t${k}" data-cabe style="left:262px;width:740px;top:${y0 - 10 + k * dy}px;font-size:72px;line-height:100px">${txt(i.texto)}</div>`).join("");
  } else {
    const x0 = 130, larg = 1660, dx = larg / n, L = n < 4 ? 230 : n < 5 ? 200 : 148, m = L / 2, y = 500 + m * .4;
    html += `<div class="a" style="left:${x0 + dx / 2}px;top:${y - 3}px;width:${dx * (n - 1)}px;height:6px;background:${C.linha};opacity:.3"></div><div class="a" id="pr" style="left:${x0 + dx / 2}px;top:${y - 5}px;width:${dx * (n - 1)}px;height:10px;background:${C.neon};box-shadow:0 0 20px ${C.neon};transform-origin:0 0"></div>`;
    html += d.itens.map((i, k) => `<div class="a no" id="n${k}" style="left:${x0 + dx * (k + .5) - m}px;top:${y - m}px;width:${L}px;height:${L}px"><div class="f vidro corte" style="background:${C.fundo2}"></div><div class="f aceso corte lit" style="opacity:0"></div>${i.icone ? `<div class="a" style="left:${L * .26}px;top:${L * .26}px">${ic(i.icone, Math.round(L * .48))}</div>` : `<div class="f nw" style="text-align:center;font-size:${L * .56}px;line-height:${L}px">${k + 1}</div>`}</div><div class="a et" id="t${k}" data-cabe="170" style="left:${x0 + dx * k + 14}px;width:${dx - 28}px;top:${y + m + 36}px;text-align:center;font-size:${n > 4 ? 46 : 64}px;line-height:1.1">${txt(i.texto)}</div>${i.icone ? `<div class="a nw dados" id="q${k}" style="left:${x0 + dx * k}px;width:${dx}px;top:${y - m - (n > 4 ? 60 : 82)}px;text-align:center;font-size:${n > 4 ? 34 : 40}px;color:${C.apoio}">${k + 1}</div>` : ""}`).join("");
  }
  cheia(html);
  if (topo) tl.fromTo("#tt", { clipPath: "inset(0 100% -10% 0)" }, { clipPath: "inset(0 0% -10% 0)", duration: .55, ease: "power3.inOut" }, .05);
  tl.set("#pr", { [EM_PE ? "scaleY" : "scaleX"]: 0 }, 0);
  d.itens.forEach((i, k) => {
    const t = i.t;
    tl.from(`#n${k}`, { scale: 0, rotate: -45, opacity: 0, duration: .45, ease: "back.out(1.8)" }, Math.max(.05, .15 + k * .07));
    tl.to("#pr", { [EM_PE ? "scaleY" : "scaleX"]: n > 1 ? k / (n - 1) : 1, duration: .45, ease: "power3.inOut" }, Math.max(.1, t - .3));
    tl.fromTo(`#n${k} .lit`, { opacity: 0 }, { opacity: 1, duration: .2 }, t);
    tl.fromTo(`#n${k}`, { scale: 1 }, { scale: 1.16, duration: .22, yoyo: true, repeat: 1, ease: "power2.out", immediateRender: false }, t);
    tl.from(`#t${k}`, { y: 50, opacity: 0, duration: .4, ease: "power3.out" }, t);
    if (k + 1 < n) tl.to(`#n${k} .lit`, { opacity: .35, duration: .3 }, d.itens[k + 1].t);
  });
};
