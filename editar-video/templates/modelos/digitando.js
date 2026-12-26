// Campo de texto sendo digitado
MODELO = () => {
  const w = EM_PE ? 940 : 1440, x = (W - w) / 2, fs = EM_PE ? 92 : 104, h0 = EM_PE ? 640 : 480, dur = Math.max(.6, Math.min(D - 1.1, d.texto.length * .055));
  cheia(`<div class="a" id="jn" style="left:${x}px;top:0;width:${w}px;height:${h0}px"><div class="f vidro corte"></div><div class="a" style="left:0;right:0;top:0;height:78px;background:${C.linha};opacity:.13"></div>
<div class="a nw dados" data-cabe style="left:96px;top:19px;width:${w - 200}px;font-size:30px;color:${C.apoio}">${txt(d.titulo || "digite aqui")}</div><div class="a" style="left:44px;top:28px;width:22px;height:22px;transform:rotate(45deg);background:${C.neon}"></div>
<div class="a" id="tx" data-cabe="${h0 - 190}" style="left:52px;top:116px;width:${w - 110}px;font-size:${fs}px;line-height:1.14">${[...d.texto].map((c) => `<span class="ch">${txt(c)}</span>`).join("")}<span id="cr" style="display:inline-block;width:7px;height:.86em;margin-left:6px;vertical-align:-.1em;background:${C.neon};box-shadow:0 0 16px ${C.neon}"></span></div>
<div class="a" id="bt" style="right:40px;bottom:34px;width:92px;height:68px"><div class="f aceso corte" style="clip-path:polygon(0 0,82% 0,100% 24%,100% 100%,18% 100%,0 76%)"></div><div class="a" style="left:27px;top:15px">${ic("play", 38, "#fff", 6)}</div></div></div>`);
  // a caixa acompanha o texto: uma linha não deixa metade dela vazia
  const jn = document.getElementById("jn"), h = Math.min(h0, document.getElementById("tx").scrollHeight + 250);
  jn.style.height = h + "px"; jn.style.top = (H - h) / 2 - 10 + "px";
  const cs = [...document.querySelectorAll(".ch")], cr = document.getElementById("cr"), o = { v: 0 };
  tl.from("#jn", { y: 160, z: -500, rotateX: 26, transformPerspective: 1400, opacity: 0, duration: .55, ease: "expo.out" }, 0);
  const pinta = () => { const k = Math.round(o.v); cs.forEach((c, i) => { c.style.display = i < k ? "" : "none"; }); };
  pinta();
  tl.to(o, { v: cs.length, duration: dur, ease: "none", onUpdate: pinta }, .4);
  tl.fromTo(cr, { opacity: 1 }, { opacity: 0, duration: .01, repeat: Math.max(1, Math.floor((D - dur - .5) / .32)), repeatDelay: .31, yoyo: true }, .4 + dur);
  tl.fromTo("#bt", { scale: 1 }, { scale: .82, duration: .1, yoyo: true, repeat: 1 }, .5 + dur);
  tl.fromTo("#jn", { rotateY: -3, transformPerspective: 1600 }, { rotateY: 3, duration: D - .6, ease: "sine.inOut", immediateRender: false }, .56);
};
