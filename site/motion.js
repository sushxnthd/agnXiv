(()=>{

    if (new URL(location.href).searchParams.get("hero") !== "white") { // ?hero=white shows the earlier white hero
      const root = document.documentElement, st = document.querySelector("[data-st]"), fig = st.querySelector(".st-fig"), lead = st.querySelector(".st-lead");
      root.classList.add("hero-blue");
      for (const b of st.querySelectorAll(".btn")) b.classList.add("is-white");
      const doors = document.querySelectorAll("[data-bar] .btn");
      const field = st.insertBefore(Object.assign(document.createElement("canvas"), { className: "st-field" }), st.firstChild), ctx = field.getContext("2d");
      field.setAttribute("aria-hidden", "true");
      let foot = 0; // where the blue ends, from the top of the page
      // the bar is the hero's blue with white type while the blue is behind it, and the site's own bar past it
      const over = () => { const on = root.classList.toggle("bar-on-blue", scrollY + 30 < foot); for (const b of doors) b.classList.toggle("is-white", on); root.classList.toggle("bar-clear", on && scrollY < 2); };
      // (bar-clear) at the very top the bar has no fill of its own, so the lattice runs up through it and is not cut at its edge
      // statement and drawing are one block, centred in the first screen: half the height left over goes above it
      const measure = () => {
        st.style.setProperty("--spare", "0px");
        // the canvas runs on under the stage names; the block ends 3% of the drawing's width short of it
        const end = () => fig.getBoundingClientRect().bottom + scrollY - 0.03 * fig.offsetWidth;
        const top = st.getBoundingClientRect().top + scrollY, spare = Math.max(0, innerHeight - end()) / 2;
        st.style.setProperty("--spare", spare + "px");
        foot = Math.max(innerHeight, end() + 24);
        st.style.setProperty("--blue-h", foot - top + "px");
        st.style.setProperty("--under", foot - (fig.getBoundingClientRect().bottom + scrollY) + "px");
        over(); lay();
      };

      // ---- the pointer is a signal, and the drawing takes it in, stage by stage, left to right ----
      //   open blue   the lattice lights round the pointer and bulges away from it, its squares turning; a turned warm square under it (what is being asked)
      //   input       the pointer's height picks one of the 18 hairlines; it brightens and a dash runs along it into the model
      //   learner-1   the first screen maps onto the 12 x 12 field: the squares swell where the pointer is on that map
      //   memory      the same map picks a fact; its newest version lifts, turns and warms (recalled)
      //   context     each new recall pulses the hub and sends one warm mark out along the ribbon to the agent
      // Over a stage itself the pointer acts on it directly. Each stage answers a little after the one before it.
      const PITCH = 32, REACH_PX = 170, DECAY = 0.9, FEATHER = 88, STAGE_FEATHER = 56, BAR_FEATHER = 40, PUSH = 10;
      let cells = [], mouse = null, live = false, then = 0;
      function lay() {
        const box = field.getBoundingClientRect(), dpr = Math.min(2, devicePixelRatio || 1);
        field.width = Math.round(box.width * dpr); field.height = Math.round(box.height * dpr); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        const rect = (r, f) => ({ l: r.left - box.left, r: r.right - box.left, t: r.top - box.top, b: r.bottom - box.top, f });
        // the statement is kept clear line by line (each line of type and each button as it is drawn), not by its blocks'
        // boxes, which run far wider than the words: the lattice comes in to the text's own outline
        const words = document.createRange(), keep = [];
        for (const el of lead.children) { words.selectNodeContents(el); for (const r of words.getClientRects()) if (r.width > 1) keep.push(rect(r, FEATHER)); }
        // the drawing is kept clear part by part (its own units: input, learner-1, the lines up to context, the ribbon, memory)
        // and name by name, not as one box: the open blue beside and under the ribbon carries the lattice too
        const m = svg.getScreenCTM(), at = (x, y) => new DOMPoint(x, y).matrixTransform(m);
        for (const [x, y, w, h] of [[-558, 130, 808, 295], [LEARN.x, LEARN.y - 22, LEARN.s + 22, LEARN.s + 22], [630, 55, 535, 150], [1165, 84, 640, 28], [MEM.x, MEM.y, MEM.w, MEM.h]]) { const p = at(x, y), q = at(x + w, y + h); keep.push({ l: p.x - box.left, r: q.x - box.left, t: p.y - box.top, b: q.y - box.top, f: STAGE_FEATHER }); }
        for (const el of svg.querySelectorAll(".hs-label")) keep.push(rect(el.getBoundingClientRect(), BAR_FEATHER));
        // the bar's own words and buttons too (it sits at the top of the canvas): the lattice passes between them, never behind them
        const bar = document.querySelector("[data-bar]"), bt = bar.getBoundingClientRect().top;
        for (const el of bar.querySelectorAll(".brand, .rooms > a, .btn, .menu")) { const r = el.getBoundingClientRect(); if (r.width) keep.push({ l: r.left - box.left, r: r.right - box.left, t: r.top - bt, b: r.bottom - bt, f: BAR_FEATHER }); }
        cells = [];
        for (let y = PITCH / 2 + (box.height % PITCH) / 2; y < box.height; y += PITCH) for (let x = PITCH / 2 + (box.width % PITCH) / 2; x < box.width; x += PITCH) {
          // soft edge: a square fades out over its neighbour's feather (FEATHER px) as it nears the statement or the drawing, so neither shows its box
          const f = Math.min(...keep.map((k) => Math.min(1, Math.hypot(Math.max(k.l - x, 0, x - k.r), Math.max(k.t - y, 0, y - k.b)) / k.f))), k = f * f * (3 - 2 * f);
          if (k > 0.02) cells.push({ x, y, k, e: 0 });
        }
        paint();
      }
      function paint() {
        ctx.clearRect(0, 0, field.width, field.height);
        // the fade is by the clock, so it lasts the same on a 60 Hz and a 120 Hz screen
        const now = performance.now(), fade = Math.pow(DECAY, Math.min(4, (now - then) / 16.7)); then = now;
        let busy = false, best = null, bd = PITCH;
        if (mouse) for (const c of cells) { const d = Math.hypot(c.x - mouse.x, c.y - mouse.y); if (d < bd && c.k > 0.6) { bd = d; best = c; } }
        const ease = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
        for (const c of cells) {
          const dx = mouse ? c.x - mouse.x : 0, dy = mouse ? c.y - mouse.y : 0, d = mouse ? Math.hypot(dx, dy) : Infinity, t = Math.max(0, 1 - d / REACH_PX);
          c.e = Math.max(c.e * fade, t * t);
          if (c.e < 0.004) c.e = 0; else busy = true;
          if (c === best) continue;
          ctx.fillStyle = `rgba(255,255,255,${((0.16 + 0.74 * c.e) * c.k).toFixed(3)})`;
          // the same lens as the deployment drawings (src/lib/pixelart.ts): squares push away from the pointer, swell and
          // turn 45 degrees; what the pointer has passed stays lit, turns back and fades. Reduced motion: light only.
          const b = calm ? 0 : ease(0, 1, t) * c.k, turn = calm ? 0 : ease(0.35, 0.65, c.e) * c.k;
          const x = c.x + (b && d > 0.001 ? (dx / d) * b * PUSH : 0), y = c.y + (b && d > 0.001 ? (dy / d) * b * PUSH : 0);
          const s = 2 + 6 * c.e * c.k * (1 - turn * 0.3), r = s / 2; // a turned square is 1.41 wide, so it grows a little less
          if (!turn) { ctx.fillRect(x - r, y - r, s, s); continue; }
          const a = turn * Math.PI / 4, cs = Math.cos(a) * r, sn = Math.sin(a) * r;
          ctx.beginPath(); ctx.moveTo(x - cs + sn, y - sn - cs); ctx.lineTo(x + cs + sn, y + sn - cs); ctx.lineTo(x + cs - sn, y + sn + cs); ctx.lineTo(x - cs - sn, y - sn + cs); ctx.fill();
        }
        if (best) { ctx.save(); ctx.translate(best.x, best.y); ctx.rotate(Math.PI / 4); ctx.fillStyle = "#bdbdb9"; ctx.fillRect(-5, -5, 10, 10); ctx.restore(); }
        live = busy;
        if (busy) requestAnimationFrame(paint);
      }

      const svg = st.querySelector(".hs-svg"), NS = svg.namespaceURI;
      const calm = matchMedia("(prefers-reduced-motion: reduce)").matches; // then only light and colour change, nothing moves
      const cid = svg.getAttributeNames().find((n) => n.startsWith("data-astro-cid")); // so made shapes take the drawing's own styles
      const make = (tag, cls, attrs) => { const el = document.createElementNS(NS, tag); el.setAttribute("class", cls); if (cid) el.setAttribute(cid, ""); for (const k in attrs) el.setAttribute(k, attrs[k]); return el; };
      const mid = (r) => ({ x: +r.getAttribute("x") + r.getAttribute("width") / 2, y: +r.getAttribute("y") + r.getAttribute("height") / 2 });
      const hairs = [...svg.querySelectorAll(".hs-in .hs-hair")]; // top to bottom
      const dots = [...svg.querySelectorAll(".hs-cell")].map((el) => ({ el, ...mid(el), m: parseFloat(el.style.getPropertyValue("--m")) || 1, on: false }));
      const facts = [...svg.querySelectorAll(".hs-fact")].map((el) => ({ el, top: el.querySelector(".hs-ink") })).filter((f) => f.top).map((f) => ({ el: f.el, ...mid(f.top) }));
      const hub = svg.querySelector(".hs-hub"), HUB = mid(hub);
      const file = svg.querySelector(".hs-file"), recs = file.querySelectorAll(".hs-rec"), GAP = recs[1].getAttribute("x") - recs[0].getAttribute("x");
      const pulse = svg.querySelector(".hs-in").appendChild(make("path", "hs-heavy hs-pulse", {}));
      const LEARN = { x: 250, y: 140, s: 260 }, MEM = { x: 590, y: 205, w: 537, h: 208 }, REACH = 80; // the drawing's own geometry (HeroStages)
      const within = (p, x, y, w, h, pad) => p.x > x - pad && p.x < x + w + pad && p.y > y - pad && p.y < y + h + pad;
      const NAV = parseFloat(getComputedStyle(root).getPropertyValue("--nav-h")) || 60; // the lattice starts under the bar
      let sig = null, hot = -1, near = null, queued = false, lastPulse = 0, lastOut = 0;
      const draw = () => {
        queued = false;
        // input
        const line = sig ? Math.round(sig.v * (hairs.length - 1)) : -1;
        if (line !== hot) {
          hairs[hot]?.classList.remove("is-hot"); hairs[line]?.classList.add("is-hot"); hot = line;
          if (line >= 0 && !calm && performance.now() - lastPulse > 260) {
            lastPulse = performance.now();
            const P = hairs[line].getTotalLength(), L = 26;
            pulse.setAttribute("d", hairs[line].getAttribute("d")); pulse.setAttribute("stroke-dasharray", `${L} ${P + L}`);
            pulse.animate([{ strokeDashoffset: -(P - 460), opacity: 0 }, { opacity: 1, offset: 0.2 }, { opacity: 1, offset: 0.75 }, { strokeDashoffset: -(P - L), opacity: 0 }], { duration: 520, easing: "cubic-bezier(0.23, 1, 0.32, 1)" });
          }
        }
        // learner-1
        const lp = sig && (within(sig.at, LEARN.x, LEARN.y, LEARN.s, LEARN.s, 16) ? sig.at : { x: LEARN.x + 10 + sig.u * 240, y: LEARN.y + 10 + sig.v * 240 });
        if (!calm) for (const c of dots) {
          const t = lp ? Math.max(0, 1 - Math.hypot(c.x - lp.x, c.y - lp.y) / REACH) : 0;
          if (!t && !c.on) continue;
          c.on = t > 0;
          t ? c.el.style.setProperty("--k", (t * t * (3 - 2 * t)).toFixed(3)) : c.el.style.removeProperty("--k");
        }
        // memory
        const mp = sig && (within(sig.at, MEM.x, MEM.y, MEM.w, MEM.h, 24) ? sig.at : { x: MEM.x + 10 + sig.u * (MEM.w - 20), y: MEM.y + 10 + sig.v * (MEM.h - 20) });
        let best = null, d = Infinity;
        if (mp) for (const f of facts) { const k = Math.hypot(f.x - mp.x, f.y - mp.y); if (k < d) { d = k; best = f; } }
        if (best !== near) {
          near?.el.classList.remove("is-near"); best?.el.classList.add("is-near"); near = best;
          // context: the recall reaches the hub, which hands one mark on to the agent
          if (best && !calm && performance.now() - lastOut > 520) {
            lastOut = performance.now();
            hub.animate([{ transform: "scale(1)" }, { transform: "scale(1.1)" }, { transform: "scale(1)" }], { duration: 320, delay: 200, easing: "cubic-bezier(0.23, 1, 0.32, 1)" });
            // the file on the ribbon steps one place on, so a mark comes out of the hub; a step is one gap, so the end is seamless
            // not while the ribbon's own step is under way (1.7 to 3.3 s of its 8 s clock): two at once would leave a hole by the hub
            const own = file.getAnimations().find((x) => x.animationName === "hs-file"), at = own ? own.currentTime % 8000 : 0;
            if (at < 1400 || at > 3400) file.animate([{ translate: "0 0" }, { translate: `${GAP}px 0` }], { duration: 700, delay: 240, easing: "cubic-bezier(0.77, 0, 0.175, 1)", composite: "add" });
          }
        }
      };
      const tell = (e) => {
        const box = field.getBoundingClientRect(), inside = e && e.clientY < box.bottom && e.clientY > box.top;
        mouse = inside ? { x: e.clientX - box.left, y: e.clientY - box.top } : null;
        sig = inside ? { u: mouse.x / box.width, v: Math.max(0, Math.min(1, (mouse.y - NAV) / (box.height - NAV))), at: new DOMPoint(e.clientX, e.clientY).matrixTransform(svg.getScreenCTM().inverse()) } : null;
        if (!live) { live = true; requestAnimationFrame(paint); }
        if (!queued) { queued = true; requestAnimationFrame(draw); }
      };
      if (matchMedia("(hover: hover) and (pointer: fine)").matches) {
        // on the window, so it works over the text, the open blue and the drawing alike
        addEventListener("pointermove", tell, { passive: true });
        root.addEventListener("pointerleave", () => tell(null));
      }

      addEventListener("resize", measure);
      addEventListener("load", measure);
      document.fonts.ready.then(measure);
      setTimeout(measure, 900); // after the hero's arrival has settled
      addEventListener("scroll", over, { passive: true });
      measure();
    }
  
})();
(()=>{const e=cb=>cb(new AbortController().signal);var t={loop:7600,arrive:460,light:380,turn:550,move:520,pulse:620,out:6400,outFor:420},n=e=>{if(e<=0)return 0;if(e>=1)return 1;let t=0,n=1;for(let r=0;r<24;r++){let r=(t+n)/2;3*(1-r)**2*r*.4+3*(1-r)*r*r*.2+r**3<e?t=r:n=r}let r=(t+n)/2;return 3*(1-r)*r*r+r**3},r=(e,t,r)=>n((e-t)/r),i=(e,t)=>t in e.dataset?Number(e.dataset[t]):null;e(e=>{if(!matchMedia(`(prefers-reduced-motion: reduce)`).matches)for(let n of document.querySelectorAll(`[data-sheet]`)){let a=[...n.querySelectorAll(`[data-at], [data-lit], [data-turn], [data-pulse], [data-steps]`)].map(e=>({el:e,at:i(e,`at`),arrive:i(e,`for`)??t.arrive,leave:t.out+(i(e,`out`)??0),turn:i(e,`turn`),pulse:i(e,`pulse`),lit:e.dataset.lit?.split(`,`).map(Number)??null,steps:e.dataset.steps?.split(`,`).map(Number)??null})),o=0,s=0,c=e=>{let n=(e-o)%t.loop;for(let e of a){let i=e.el.style;e.at!==null&&i.setProperty(`--o`,String(r(n,e.at,e.arrive)-r(n,e.leave,t.outFor))),e.lit&&i.setProperty(`--h`,String(r(n,e.lit[0],t.light)-r(n,e.lit[1],t.light))),e.turn!==null&&i.setProperty(`--p`,String(r(n,e.turn,t.turn)-r(n,t.out,t.turn))),e.steps&&i.setProperty(`--i`,String(e.steps.slice(1).reduce((e,i)=>e+r(n,i-t.move*.6,t.move),0)-(e.steps.length-1)*r(n,t.out,t.move))),e.pulse!==null&&i.setProperty(`--q`,String(Math.sin(Math.PI*Math.min(1,Math.max(0,(n-e.pulse)/t.pulse)))))}s=requestAnimationFrame(c)},l=new IntersectionObserver(([e])=>{cancelAnimationFrame(s),n.classList.toggle(`is-live`,e.isIntersecting),e.isIntersecting&&(o=performance.now(),s=requestAnimationFrame(c))},{threshold:.35});l.observe(n),e.addEventListener(`abort`,()=>{l.disconnect(),cancelAnimationFrame(s)},{once:!0})}});})();
(()=>{
const stage=document.querySelector('.hs');
new IntersectionObserver(([entry])=>stage.classList.toggle('is-paused',!entry.isIntersecting),{threshold:.05}).observe(stage);
const field=document.querySelector('[data-foot-field]');
if(field){
 const panel=field.parentElement,ctx=field.getContext('2d');
 function paint(point){
   const {width:w,height:h,left,top}=panel.getBoundingClientRect(),ratio=Math.min(devicePixelRatio||1,2);
   if(!w||!h)return;
   if(field.width!==Math.round(w*ratio)||field.height!==Math.round(h*ratio)){field.width=Math.round(w*ratio);field.height=Math.round(h*ratio)}
   ctx.setTransform(ratio,0,0,ratio,0,0);ctx.clearRect(0,0,w,h);
   const unit=w<600?16:23;
   for(let i=unit;i<w;i+=unit)for(let j=unit;j<h;j+=unit){
    const q=Math.sin(i*.035+j*.012)+Math.cos(i*.014-j*.023);
    const d=point?Math.max(0,1-Math.hypot(i-point.clientX+left,j-point.clientY+top)/128):0;
    const a=1.1+Math.max(0,q)*1.35+d*5;
    ctx.fillStyle='rgba(20,20,20,'+(.18+.08*q+d*.5)+')';
    ctx.fillRect(i-a/2,j-a/2,a,a)
   }
 }
 new ResizeObserver(()=>paint()).observe(panel);
 if(!matchMedia('(prefers-reduced-motion: reduce)').matches){
  panel.addEventListener('pointermove',e=>paint(e),{passive:true});
  panel.addEventListener('pointerleave',()=>paint());
 }
}
})();
