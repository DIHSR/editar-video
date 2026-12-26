// Chamada para ação: cada botão é apertado quando você fala dele
MODELO = () => {
  const n = d.itens.length, h = n > 3 ? 128 : 150;
  painel(`${d.titulo ? `<div class="nw" id="tt" data-cabe style="font-size:80px;width:680px;margin-bottom:22px;text-shadow:0 4px 30px ${C.fundo}">${txt(d.titulo)}</div>` : ""}
<div id="bx" style="position:relative">${d.itens.map((i, k) => `<div class="bt" id="b${k}" style="position:relative;height:${h}px;margin-bottom:22px"><div class="f vidro corte"></div><div class="f aceso corte lit" style="opacity:0"></div><div class="a on" style="inset:0;opacity:0;box-shadow:inset 0 0 0 5px ${C.neon}"></div>
<div class="a icn" style="left:36px;top:${(h - 78) / 2}px;width:78px;height:78px">${ic(i.tipo, 78)}</div><div class="a nw" data-cabe style="left:146px;width:450px;top:0;font-size:56px;line-height:${h}px">${txt(i.texto)}</div><div class="a ok" style="right:28px;top:${(h - 44) / 2}px;opacity:0">${ic("check", 44, C.destaque, 7)}</div></div>`).join("")}
<svg class="a" id="mo" style="left:0;top:0" width="60" height="74" viewBox="0 0 44 54"><path d="M4 3l32 26-15 2-8 14z" fill="#fff" stroke="${C.fundo}" stroke-width="3"/></svg></div>`, 900);
  tl.from("#tt", { x: S * 80, opacity: 0, duration: .45, ease: "power3.out" }, .05);
  tl.set("#mo", { x: 640, y: n * (h + 22) + 40, opacity: 0 }, 0);
  d.itens.forEach((i, k) => {
    const t = i.t, y = k * (h + 22) + h * .52;
    tl.fromTo(`#b${k}`, { x: S * 260, opacity: 0, rotateY: -S * 36, transformPerspective: 1200 }, { x: 0, opacity: 1, rotateY: 0, duration: .5, ease: "expo.out" }, Math.max(0, Math.min(t - .3, .1 + k * .12)));
    tl.to("#mo", { x: 540, y, opacity: 1, duration: .32, ease: "power2.inOut" }, Math.max(.05, t - .22));
    tl.to("#mo", { scale: .8, transformOrigin: "0 0", duration: .08, yoyo: true, repeat: 1 }, t + .12);
    tl.fromTo(`#b${k}`, { scale: 1 }, { scale: .96, duration: .09, yoyo: true, repeat: 1, immediateRender: false }, t + .12);
    tl.to(`#b${k} .lit`, { opacity: 1, duration: .12 }, t + .18);
    tl.fromTo(`#b${k} .on`, { opacity: .9, scale: 1 }, { opacity: 0, scale: 1.12, duration: .55, ease: "power2.out", immediateRender: false }, t + .18);
    tl.fromTo(`#b${k} .icn`, { rotate: 0, scale: 1 }, { rotate: i.tipo === "sino" ? 22 : 0, scale: 1.2, duration: .16, yoyo: true, repeat: 3, ease: "sine.inOut", immediateRender: false }, t + .2);
    tl.fromTo(`#b${k} .ok`, { opacity: 0, scale: .3 }, { opacity: 1, scale: 1, duration: .3, ease: "back.out(2.5)" }, t + .4);
  });
  const ult = d.itens[n - 1].t + 1;
  if (D - ult > 1) tl.to("#mo", { x: "+=26", y: "+=18", duration: .8, yoyo: true, repeat: Math.floor((D - ult) / .8), ease: "sine.inOut" }, ult);
};
