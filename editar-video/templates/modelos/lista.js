// Itens que entram e acendem no tempo da fala
MODELO = () => {
  const n = d.itens.length, h = n > 4 ? 112 : n > 3 ? 128 : 146, v = 20, com = d.itens.some((i) => i.detalhe);
  const it = d.itens.map((i, k) => `<div class="it" id="i${k}" style="position:relative;height:${h}px;margin-bottom:${v}px"><div class="f vidro corte"></div><div class="f aceso corte lit" style="opacity:0"></div>
<div class="f corte" style="overflow:hidden"><div class="a br" style="top:0;left:-160px;width:120px;height:100%;background:linear-gradient(90deg,transparent,#ffffff55,transparent);transform:skewX(-20deg)"></div></div>
<div class="a fio" style="left:0;top:26px;bottom:26px"></div><div class="a icn" style="left:34px;top:${(h - 62) / 2}px">${ic(i.icone || "check", 62)}</div>
<div class="a nw" data-cabe style="left:126px;width:470px;top:${i.detalhe ? h / 2 - 48 : h / 2 - 31}px;font-size:${i.detalhe ? 48 : 54}px;line-height:1.14">${txt(i.texto)}</div>
${i.detalhe ? `<div class="a nw dados" data-cabe style="left:127px;width:470px;top:${h / 2 + 12}px;font-size:26px;color:${C.apoio}">${txt(i.detalhe)}</div>` : ""}
<div class="a ok" style="right:26px;top:${(h - 38) / 2}px;opacity:0">${ic("check", 38, C.destaque, 7)}</div></div>`).join("");
  painel(`${d.titulo ? `<div style="position:relative;height:112px"><div class="nw" id="tt" data-cabe style="font-size:80px;line-height:1.05;width:680px;text-shadow:0 4px 30px ${C.fundo}">${txt(d.titulo)}</div><div class="a" id="tl" style="left:2px;top:92px;width:420px;height:5px;background:${C.neon};box-shadow:0 0 16px ${C.neon};transform-origin:0 0"></div></div>` : ""}${it}`, 900);
  if (d.titulo) {
    tl.fromTo("#tt", { clipPath: "inset(0 100% -20% 0)" }, { clipPath: "inset(0 0% -20% 0)", duration: .5, ease: "power3.inOut" }, .05);
    tl.from("#tl", { scaleX: 0, duration: .6, ease: "power3.out" }, .25);
    tl.to("#tl", { width: 250, duration: 1.6, ease: "sine.inOut", yoyo: true, repeat: Math.max(1, Math.floor(D / 1.6) - 1) }, .9);
  }
  d.itens.forEach((i, k) => {
    const t = i.t, prox = k + 1 < n ? d.itens[k + 1].t : D;
    tl.fromTo(`#i${k}`, { x: S * 260, opacity: 0, rotateY: -S * 36, transformPerspective: 1200 }, { x: 0, opacity: 1, rotateY: 0, duration: .55, ease: "expo.out" }, Math.max(0, t - .16));
    tl.fromTo(`#i${k} .lit`, { opacity: 0 }, { opacity: 1, duration: .22 }, t);
    tl.fromTo(`#i${k} .br`, { x: 0 }, { x: 1000, duration: .8, ease: "power2.out" }, t + .05);
    tl.fromTo(`#i${k} .icn`, { scale: .4, rotate: -25 }, { scale: 1, rotate: 0, duration: .5, ease: "back.out(2.2)" }, Math.max(0, t - .05));
    if (k + 1 < n) {
      tl.to(`#i${k} .lit`, { opacity: 0, duration: .3 }, prox - .05);
      tl.fromTo(`#i${k} .ok`, { opacity: 0, scale: .3 }, { opacity: 1, scale: 1, duration: .35, ease: "back.out(2.5)" }, prox - .02);
    }
    // enquanto o item é explicado, a luz passa de novo
    for (let q = t + 1.5; q < prox - .9; q += 1.7) tl.fromTo(`#i${k} .br`, { x: 0 }, { x: 1000, duration: 1, ease: "power1.inOut", immediateRender: false }, q);
  });
};
