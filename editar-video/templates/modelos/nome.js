// Nome e profissão, na parte de baixo
MODELO = () => {
  const y = EM_PE ? H * .705 : H - 250, x = EM_PE ? 70 : 96, w = EM_PE ? W - 140 : 860, l = d.logo ? 168 : 0;
  palco.innerHTML = `<div class="a" id="n" style="left:${x}px;top:${y}px;width:${w}px;height:164px">
${l ? `<div class="a vidro corte" id="lg" style="left:0;top:0;width:150px;height:164px"><img src="logo" style="position:absolute;inset:18px;width:114px;height:128px;object-fit:contain"></div>` : ""}
<div class="a" id="cx" style="left:${l}px;top:0;height:164px;width:auto;max-width:${w - l}px"><div class="f vidro corte"></div><div class="a fio" id="fi" style="left:0;top:26px;height:112px"></div>
<div style="padding:20px 54px 18px 40px;position:relative"><div class="nw" id="nm" data-cabe style="font-size:76px;line-height:1.05;max-width:${w - l - 94}px">${letras(d.nome)}</div><div class="nw dados" id="pf" data-cabe style="font-size:31px;margin-top:8px;color:${C.apoio};max-width:${w - l - 94}px">${txt(d.profissao || "")}</div></div>
<div class="a" id="br" style="left:0;bottom:0;height:4px;width:100%;background:linear-gradient(90deg,${C.destaque},transparent);transform-origin:0 0"></div></div></div>`;
  cabe(palco);
  if (!d.profissao) document.getElementById("nm").style.marginTop = "22px";
  tl.fromTo("#cx", { clipPath: "inset(0 100% 0 0)" }, { clipPath: "inset(0 0% 0 0)", duration: .5, ease: "power3.inOut" }, .05);
  if (l) tl.from("#lg", { scale: .5, opacity: 0, duration: .45, ease: "back.out(1.7)" }, 0);
  tl.from("#nm .lt", { y: 60, opacity: 0, duration: .4, stagger: .02, ease: "power3.out" }, .25);
  tl.from("#pf", { x: -40, opacity: 0, duration: .4, ease: "power3.out" }, .5);
  tl.from("#br", { scaleX: 0, duration: 1.1, ease: "power2.out" }, .4);
  tl.fromTo("#br", { opacity: 1 }, { opacity: .45, duration: .7, repeat: Math.max(1, Math.floor(D / .7) - 2), yoyo: true, ease: "sine.inOut" }, 1.4);
  tl.fromTo("#n", { x: 0 }, { x: 14, duration: D, ease: "none" }, 0);
  if (!d.fica) tl.to("#cx", { clipPath: "inset(0 0 0 100%)", duration: .35, ease: "power3.in" }, D - .38);
  if (l && !d.fica) tl.to("#lg", { opacity: 0, duration: .25 }, D - .3);
};
