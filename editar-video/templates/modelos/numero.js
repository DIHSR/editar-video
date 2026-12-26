// Número grande que conta até o valor
MODELO = () => {
  let tq = "";
  for (let i = 0; i <= 60; i++) tq += `<path d="M${10 + i * 11} ${i % 5 ? 14 : 2}V34" stroke="${i % 5 ? C.linha : C.apoio}" stroke-width="3" opacity="${i % 5 ? .5 : .95}"/>`;
  painel(`<div id="nb" style="position:relative;height:${d.rotulo ? 470 : 390}px"><div class="nw" id="nn" data-cabe style="width:680px;font-size:300px;line-height:1.12;text-shadow:0 0 70px ${C.principal},0 8px 50px ${C.fundo}"><span style="font-size:.5em;color:${C.neon};vertical-align:.28em">${txt(d.antes || "")}</span><span id="v">${nbr(d.valor, d.casas || 0)}</span><span style="font-size:.5em;color:${C.neon};vertical-align:.28em">${txt(d.depois || "")}</span></div>
<svg class="a" id="rg" style="left:0;top:344px" width="680" height="40">${tq}</svg><div class="a" id="pr" style="left:10px;top:382px;width:660px;height:5px;background:linear-gradient(90deg,${C.vivo},${C.neon});box-shadow:0 0 16px ${C.neon};transform-origin:0 0"></div>
<div class="a" id="ag" style="left:8px;top:338px;width:5px;height:50px;background:${C.destaque};box-shadow:0 0 16px ${C.destaque}"></div>
${d.rotulo ? `<div class="a nw" id="rt" data-cabe style="left:8px;top:404px;width:664px;font-size:46px;font-weight:600;text-shadow:0 2px 20px ${C.fundo}">${txt(d.rotulo)}</div>` : ""}</div>`);
  const dur = Math.min(1.5, D - d.t - .7);
  tl.from("#nn", { y: 90, opacity: 0, duration: .45, ease: "power3.out" }, Math.max(0, d.t - .3));
  conta("#v", d.valor, d.t - .05, dur, d.casas || 0, d.de_valor || 0);
  tl.from("#rg path", { scaleY: 0, transformOrigin: "50% 100%", duration: .3, stagger: .008 }, .05);
  tl.from("#pr", { scaleX: 0, duration: dur, ease: "power2.out" }, d.t);
  tl.fromTo("#ag", { x: 0 }, { x: 660, duration: dur, ease: "power2.out" }, d.t);
  tl.from("#rt", { x: S * 50, opacity: 0, duration: .4, ease: "power3.out" }, d.t + .25);
  tl.fromTo("#nn", { scale: 1.06 }, { scale: 1, transformOrigin: "0 60%", duration: .35, ease: "back.out(3)", immediateRender: false }, d.t + dur - .05);
  tl.fromTo("#ag", { opacity: 1 }, { opacity: .35, duration: .45, yoyo: true, repeat: Math.max(1, Math.floor((D - d.t - dur) / .45)), immediateRender: false }, d.t + dur);
};
