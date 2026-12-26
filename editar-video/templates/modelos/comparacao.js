// Errado e certo lado a lado (em pé: um em cima do outro)
MODELO = () => {
  const nit = Math.max(1, (d.errado.itens || []).length, (d.certo.itens || []).length), ih = nit < 4 ? 104 : 92, fs = nit < 4 ? 54 : 46, w = EM_PE ? 900 : 800, h = Math.min(EM_PE ? 640 : 720, 262 + nit * ih);
  const lugar = (k) => EM_PE ? [90, 960 + (k ? 40 : -40 - h)] : [k ? 1010 : 110, (1080 - h) / 2 - 10];
  const cx = (q, k) => {
    const [x, y] = lugar(k), bom = k === 1, its = q.itens || [];
    return `<div class="a" id="c${k}" style="left:${x}px;top:${y}px;width:${w}px;height:${h}px"><div class="f vidro corte"></div><div class="f aceso corte lit" style="opacity:0"></div><div class="a fio" style="left:0;top:40px;height:130px;${bom ? "" : `background:${C.linha};box-shadow:none`}"></div>
<div class="a sl" style="left:44px;top:44px">${ic(bom ? "check" : "x", 108, bom ? C.destaque : C.linha, 7)}</div><div class="a nw" data-cabe style="left:186px;top:56px;width:${w - 230}px;font-size:80px;color:${bom ? C.texto : C.apoio}">${txt(q.titulo)}</div>
${its.map((i, j) => `<div class="a li" style="left:50px;top:${206 + j * ih}px;width:${w - 90}px;height:${ih}px"><div class="a" style="left:0;top:${ih / 2 - 8}px;width:16px;height:16px;transform:rotate(45deg);background:${bom ? C.neon : C.linha}"></div><div class="a nw" data-cabe style="left:42px;width:${w - 140}px;top:${ih / 2 - 30}px;font-size:${fs}px;font-weight:600;line-height:60px;color:${bom ? C.texto : C.apoio}">${txt(i)}</div></div>`).join("")}</div>`;
  };
  const vaga = [0, 1].map((k) => { const [x, y] = lugar(k); return `<svg class="a vg" id="v${k}" style="left:${x}px;top:${y}px" width="${w}" height="${h}" fill="none"><path d="M3 3H${w - 42}L${w - 3} 42V${h - 3}H42L3 ${h - 42}Z" stroke="${C.linha}" stroke-width="3" stroke-dasharray="18 16" opacity=".55"/></svg>`; }).join("");
  cheia(vaga + cx(d.errado, 0) + cx(d.certo, 1));
  tl.fromTo(".vg path", { strokeDashoffset: 0 }, { strokeDashoffset: -34 * Math.max(1, Math.round(D * 1.4)), duration: D, ease: "none" }, 0);
  [d.t_errado, d.t_certo].forEach((t, k) => {
    tl.from(`#c${k}`, { x: EM_PE ? 0 : k ? 420 : -420, y: EM_PE ? 260 : 0, z: -900, rotateY: EM_PE ? 0 : k ? -42 : 42, transformPerspective: 1400, opacity: 0, duration: .75, ease: "expo.out" }, Math.max(0, t - .25));
    tl.to(`#v${k}`, { opacity: 0, duration: .3 }, t + .1);
    tl.from(`#c${k} .sl path`, { attr: { "stroke-dasharray": "0 200" }, duration: .5, ease: "power2.out" }, t + .1);
    tl.from(`#c${k} .sl`, { scale: 1.8, opacity: 0, duration: .35, ease: "back.out(2)" }, t + .05);
    tl.from(`#c${k} .li`, { x: -50, opacity: 0, duration: .4, stagger: .14, ease: "power3.out" }, t + .3);
  });
  tl.to("#c0", { opacity: .72, scale: .97, duration: .45, ease: "power2.out" }, d.t_certo);
  tl.to("#c1 .lit", { opacity: .85, duration: .35 }, d.t_certo + .2);
  tl.fromTo("#c1", { scale: 1 }, { scale: 1.02, duration: Math.max(.5, D - d.t_certo - .8), ease: "sine.inOut", immediateRender: false }, d.t_certo + .7);
};
