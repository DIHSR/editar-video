// Cartões que vêm do fundo em 3D
MODELO = () => {
  const n = d.itens.length, col = EM_PE ? (n > 4 ? 2 : 1) : n <= 3 ? n : n === 4 ? 2 : 3, lin = Math.ceil(n / col), topo = d.titulo ? (EM_PE ? 350 : 250) : 90, base = EM_PE ? 1560 : H - 90, mw = EM_PE ? 930 : 1660, v = 34;
  const w = (mw - v * (col - 1)) / col, h = Math.min(EM_PE ? 330 : 420, (base - topo - v * (lin - 1)) / lin), y0 = topo + (base - topo - (h * lin + v * (lin - 1))) / 2, deitado = w / h > 1.7;
  const cs = d.itens.map((i, k) => {
    const l = Math.floor(k / col), na = l === lin - 1 ? n - l * col : col, c = k % col, x = (W - (na * w + (na - 1) * v)) / 2 + c * (w + v), t = Math.min(110, h * .36);
    const rot = `font-size:58px;line-height:1.06`, vlr = i.valor != null;
    const corpo = vlr ? `<div class="nw" data-cabe style="font-size:${Math.min(130, h * .42)}px;line-height:1;color:${C.neon};max-width:${deitado ? w * .46 : w - 76}px">${txt(i.valor)}</div>` : ic(i.icone || "estrela", t, C.neon, 3.6), canto = vlr && i.icone && !deitado ? `<div class="a" style="right:36px;top:40px;opacity:.75">${ic(i.icone, Math.min(84, h * .24), C.linha, 4)}</div>` : "";
    return `<div class="a cd" id="k${k}" style="left:${x}px;top:${y0 + l * (h + v)}px;width:${w}px;height:${h}px"><div class="f vidro corte"></div><div class="f aceso corte lit" style="opacity:0"></div><div class="a fio" style="left:0;top:32px;height:${h * .34}px"></div>
${deitado ? `<div class="f" style="display:flex;align-items:center;gap:36px;padding:0 34px 0 46px"><div style="flex:none">${corpo}</div><div data-cabe="${h - 30}" style="flex:1;min-width:0;${rot}">${txt(i.texto)}</div></div>` : `<div class="a" style="left:44px;top:38px">${corpo}</div>${canto}<div class="a" data-cabe="${h * .42}" style="left:42px;width:${w - 78}px;bottom:34px;${rot}">${txt(i.texto)}</div>`}</div>`;
  }).join("");
  cheia(`${d.titulo ? `<div class="a nw" id="tt" data-cabe style="left:${EM_PE ? 75 : 130}px;top:${EM_PE ? 200 : 96}px;width:${mw}px;font-size:92px">${txt(d.titulo)}</div>` : ""}<div class="f" style="perspective:1500px"><div class="f" id="mu" style="transform-style:preserve-3d">${cs}</div></div>`);
  if (d.titulo) tl.fromTo("#tt", { clipPath: "inset(0 100% -10% 0)" }, { clipPath: "inset(0 0% -10% 0)", duration: .55, ease: "power3.inOut" }, .05);
  d.itens.forEach((i, k) => {
    const c = k % col - (col - 1) / 2;
    tl.fromTo(`#k${k}`, { z: -2600, x: -c * 300, rotateY: c * -50, rotateX: 24, opacity: 0, filter: "blur(10px)" }, { z: 0, x: 0, rotateY: 0, rotateX: 0, opacity: 1, filter: "blur(0px)", duration: .8, ease: "expo.out" }, Math.max(0, i.t - .3));
    tl.fromTo(`#k${k} .lit`, { opacity: 0 }, { opacity: .9, duration: .2 }, i.t + .1);
    if (k + 1 < n) tl.to(`#k${k} .lit`, { opacity: 0, duration: .35 }, Math.max(i.t + .4, d.itens[k + 1].t));
  });
  tl.fromTo("#mu", { rotateY: -5, rotateX: 2 }, { rotateY: 5, rotateX: -2, duration: D, ease: "sine.inOut" }, 0);
};
