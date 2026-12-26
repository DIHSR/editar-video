// Frase de impacto ao lado da pessoa
MODELO = () => {
  const L = EM_PE ? 920 : 680;
  const ps = d.texto.split(" ").map((p) => `<span class="pl${p.includes("*") ? " fo" : ""}" style="display:inline-block;transform-origin:0 100%">${txt(p.replace(/\*/g, ""))}</span>`).join(" ");
  painel(`${d.antes ? `<div class="dados nw" id="an" data-cabe style="font-size:34px;color:${C.apoio};margin-bottom:16px;width:${L}px">${txt(d.antes)}</div>` : ""}
<div id="tx" data-cabe="430" style="font-size:${d.texto.length > 26 ? 96 : 128}px;line-height:1.02;width:${L}px;text-shadow:0 6px 40px ${C.fundo},0 0 18px ${C.fundo}">${ps}</div>
<div style="position:relative;height:30px;margin-top:26px"><div class="a" id="ln" style="left:0;top:12px;width:${L - 60}px;height:4px;background:linear-gradient(90deg,${C.neon},transparent);transform-origin:0 0"></div><div class="a" id="bo" style="left:0;top:4px;width:20px;height:20px;border-radius:50%;background:${C.destaque};box-shadow:0 0 22px ${C.destaque}"></div></div>`, 720, L);
  tl.from("#an", { x: S * 60, opacity: 0, duration: .4, ease: "power3.out" }, .05);
  const n = d.texto.split(" ").length, passo = Math.min(.16, (D - 1.1) / n * .6);
  tl.from(".pl", { y: 70, rotateX: -75, transformPerspective: 800, opacity: 0, duration: .5, stagger: passo, ease: "back.out(1.5)" }, .15);
  tl.fromTo(".pl", { color: C.neon }, { color: (i, el) => el.classList.contains("fo") ? C.neon : C.texto, duration: .35, stagger: passo }, .45);
  tl.from("#ln", { scaleX: 0, duration: .8, ease: "power3.out" }, .3);
  tl.from("#bo", { scale: 0, duration: .3, ease: "back.out(3)" }, .35);
  tl.fromTo("#bo", { x: 0 }, { x: L - 90, duration: D - .5, ease: "sine.inOut" }, .4);
};
