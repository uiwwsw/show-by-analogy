# Hairline 그림: fault (움직이는 버전)

[Hairline](https://github.com/lucasmarkes/hairline)(MIT, Lucas Markes) 엔진 위에서 도는 그림 코드예요. 이 파일 자체는 실행되지 않아요. 아래 코드 블록을 `<주제>.js`로 저장해서 쓰세요. 바꾸는 곳은 `PIERS` 세 줄뿐이에요.

- `x`: 기둥 위치. 그대로 둬요.
- `sev`: 0이면 정상, 0.3~0.5면 조금 위험(지붕과 틈이 생김), 0.8~1이면 고장(내려앉고 금이 가고 조각이 떨어짐).
- `ref`: 마우스를 올렸을 때 오른쪽 위에 뜨는 근거. 12자 안쪽의 파일:라인.

모듈은 왼쪽부터 계층 순으로 놓아요. 가장 심각한 기둥이 평소에 진한 선으로 강조돼요.

```js
/**
 * Fault: a pavilion on three piers, read as a codebase on three core modules.
 * Each pier carries a severity from the analysis: 0 sound, about .4 at risk,
 * 1 broken. At risk, a pier drops away from the roof and leaves a gap; broken,
 * it sinks, cracks up its face and sheds a chunk, and the roof tilts onto it.
 * The slider scales every severity together, from sound to the worst case.
 * Under the pointer a pier is chosen: the roof lifts off so its head shows,
 * and the read-out names its file. At rest the bright edge is on the worst pier.
 */
const {
  Cam, clamp, facing, fit, hull, lerp, open, poly, proj, rings, prism, ringAt, run,
  spring, stepS, tween, tset, tval, tdone, disposer, mk, solid, put, pointer, register,
} = HL;

// The analysis this figure shows. Only these three lines change from one codebase to the next.
const PIERS = [
  { x: 8, sev: 0, ref: "auth.ts" },
  { x: 48, sev: 0.4, ref: "cart.ts" },
  { x: 88, sev: 1, ref: "order.ts:42" },
];
const PW = 14, Y0 = 4, Y1 = 30, H = 62, T = 7, R = 3, B = 1.2;
const SINK = 26, GAP = 11, LIFT = 22, CRACK = 40, CHUNK = 10;
const SX0 = -8, SX1 = 112, SY0 = -6, SY1 = 42, SH = 6;
const WORST = PIERS.reduce((w, p, i) => (p.sev > PIERS[w].sev ? i : w), 0);

function mount({ stage, svg, read }, value) {
  const bag = disposer();
  const C = Cam(45, 0.5, 1.95);
  fit(C, [[SX0, SY0, 0], [SX1, SY1, 0], [SX0, SY1, 0], [SX1, SY0, 0], [SX0, SY0, H + T + LIFT], [SX1, SY0, H + T + LIFT]], 200, 170);
  const P = proj(C), front = facing(C);
  const g = mk("g", {}, svg);

  // the slab, which never moves
  const [sRing, sIn] = rings(SX0, SY0, SX1, SY1, 6, 2);
  put(solid(g), prism(P, front, sRing, sIn, 0, SH));

  // piers, back to front along x; each keeps a crack and a gap mark it may never need
  const piers = PIERS.map((p) => {
    const [ring, inner] = rings(p.x, Y0, p.x + PW, Y1, R, B);
    const s = solid(g);
    const crack = mk("path", { class: "nf" }, g);
    return { ...p, ring, inner, s, crack, k: spring(value * p.sev) };
  });
  // the chunk the broken pier sheds, lying on the slab in front of it
  const wp = PIERS[WORST];
  const [cRing, cIn] = rings(wp.x + PW + 2, Y1 + 2, wp.x + PW + 2 + CHUNK, Y1 + 2 + CHUNK * 0.8, 1.5, 0.8);
  const chunk = solid(g);
  // the roof, painted last so it covers the pier heads
  const [rRing, rIn] = rings(SX0 + 3, SY0 + 3, SX1 - 3, SY1 - 3, 5, 2);
  const roof = solid(g);
  const lift = tween(0);

  /** Where the roof's underside sits above world x: it rests on the end piers and tilts as they sink. */
  const drop = (pi) => SINK * pi.k.x;
  function roofZ(x, l) {
    const a = piers[0], b = piers[piers.length - 1];
    const za = H - drop(a), zb = H - drop(b);
    return lerp(za, zb, (x - (a.x + PW / 2)) / (b.x - a.x)) + l;
  }
  const atZ = (ring, f) => ring.map((q) => P(q.u, q.v, f(q.u)));

  let last = "";
  function draw(now) {
    const l = tval(lift, now);
    const key = piers.map((p) => p.k.x.toFixed(3)).join() + l.toFixed(2);
    if (key === last) return;
    last = key;
    piers.forEach((p, i) => {
      const end = i === 0 || i === piers.length - 1;
      const top = end ? H - drop(p) : roofZ(p.x + PW / 2, 0) - GAP * clamp(p.k.x * 2.5, 0, 1);
      put(p.s, prism(P, front, p.ring, p.inner, SH, top));
      // a crack climbs the pier's near face once it is past at-risk
      const c = clamp((p.k.x - 0.5) * 2, 0, 1), y = Y1, x = p.x + PW * 0.55;
      const pts = [];
      for (let j = 0; j <= 5; j++) pts.push(P(x + (j % 2 ? 4 : -3.5), y, SH + 4 + (j / 5) * CRACK * c));
      p.crack.setAttribute("d", c > 0.02 ? open(pts) : "");
    });
    // the chunk shows once the worst pier is past at-risk
    const ch = clamp((piers[WORST].k.x - 0.6) * 2.5, 0, 1);
    put(chunk, ch > 0.02 ? prism(P, front, cRing, cIn, SH, SH + CHUNK * 0.7 * ch) : { sil: "", crease: "" });
    const f = (u) => roofZ(u, l);
    put(roof, {
      sil: poly(hull(atZ(rRing, f).concat(atZ(rRing, (u) => f(u) + T)))),
      crease: open(atZ(run(rIn, front), (u) => f(u) + T)),
    });
  }

  const loop = register(stage, (dt, now) => {
    let moving = !tdone(lift, now);
    piers.forEach((p) => { if (stepS(p.k, dt)) moving = true; });
    draw(now);
    return moving;
  });
  bag.add(loop.unregister);

  // hit test on the piers' rest pose: nearest rest centre on screen x, inside the building's rest band
  const restX = piers.map((p) => P(p.x + PW / 2, (Y0 + Y1) / 2, H / 2)[0]);
  const yTop = P(SX0, SY0, H + T)[1] - 10, yBot = P(SX1, SY1, 0)[1] + 4;
  function hit([sx, sy]) {
    if (sy < yTop || sy > yBot) return -1;
    let best = -1, bd = 26;
    restX.forEach((rx, i) => { const d = Math.abs(sx - rx); if (d < bd) { bd = d; best = i; } });
    return best;
  }

  let act = null;
  function choose(a) {
    if (a === act) return;
    act = a;
    const mark = a < 0 ? WORST : a;
    piers.forEach((p, i) => p.s.sil.classList.toggle("hi", i === mark));
    piers.forEach((p, i) => p.crack.classList.toggle("hi", i === mark));
    tset(lift, a < 0 ? 0 : LIFT, performance.now(), 0);
    read.textContent = a < 0 ? "rest" : piers[a].sev * scale < 0.05 ? "ok" : piers[a].ref;
    loop.wake();
  }

  let scale = value;
  choose(-1);
  bag.add(pointer(stage, { move: (pt) => choose(hit(pt)), leave: () => choose(-1) }));
  bag.add(() => svg.replaceChildren());

  return {
    set: (v) => { scale = v; piers.forEach((p) => { p.k.t = v * p.sev; }); last = ""; loop.wake(); },
    destroy: bag.dispose,
  };
}

hairline({
  name: "fault",
  means: "A pavilion on three piers: a pier at risk pulls off the roof, a broken one sinks, cracks and tilts it.",
  rules: [1, 4, 5, 10],
  range: [0, 0.6, 1],
  tour: [[110, 190], [190, 200], [275, 175], null],
  mount,
});
```
