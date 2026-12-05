// THE LAST LIGHT deck V2 controller: a fixed 1920x1080 stage, presenter-driven beats, offline.
// → / Space / PgDn: the next beat of the slide (demo first), then the next slide. ← / PgUp: back.
// 1-4 belong to the slides (radio replies, code tabs). G + number + Enter jumps. R resets a demo, S skips it, M sound,
// F fullscreen, N notes, P presenter, O overview, T clock, H or ? help, Esc closes overlays.
// URL: #7 opens slide 7 · ?static keeps the image fallbacks (no WebGL) · ?qa no transitions, instant text · ?comp=A|B|C opening layout
(function () {
  "use strict";
  const params = new URLSearchParams(location.search);
  const STATIC = params.has("static"), QA = params.has("qa");
  const COMP = (params.get("comp") || "B").toUpperCase();   // B chosen after comparing A, B, C (qa/comps2.jpg)
  document.documentElement.classList.toggle("qa", QA);
  document.body.classList.add(`comp-${COMP}`);
  const stage = document.getElementById("stage");
  const all = Array.from(stage.querySelectorAll(":scope > .slide"));
  const main = all.filter((s) => !s.hasAttribute("data-appendix"));
  const appx = all.filter((s) => s.hasAttribute("data-appendix"));
  const order = main.concat(appx);
  const $ = (id) => document.getElementById(id);
  const demos = window.LLDemos || {};
  const sfx = window.LLSfx;
  let cur = -1, t0 = Date.now(), jumpBuf = null;

  // ---------- scaling (letterboxed 16:9) ----------
  function scale() {
    const vp = $("viewport"), w = vp.clientWidth, h = vp.clientHeight, s = Math.min(w / 1920, h / 1080);
    stage.style.transform = `translate(${(w - 1920 * s) / 2}px, ${(h - 1080 * s) / 2}px) scale(${s})`;
    Object.values(scenes).forEach((sc) => sc && sc.resize && sc.resize());
  }

  // ---------- 3D scenes: lazy, paused off-screen; the image fallback stays if WebGL fails ----------
  const scenes = {};
  const SCENE = {
    lighthouse: (c) => window.LL3D.lighthouse(c, { mode: "storm", comp: COMP }),
    dawn: (c) => window.LL3D.lighthouse(c, { mode: "dawn" }),
    radio: (c) => window.LL3D.radio(c),
  };
  function startScene(slide) {
    const box = slide.querySelector(".gl[data-scene]");
    if (!box || STATIC || !window.LL3D) return;
    const name = box.dataset.scene;
    if (scenes[name] === undefined) {
      scenes[name] = null;
      try {
        SCENE[name](box.querySelector("canvas")).then((sc) => {
          scenes[name] = sc;
          box.classList.add("live");
          document.documentElement.dataset[name] = "live";
          if (name === "lighthouse") sc.onStrike = (ev) => { setTimeout(() => sfx && sfx.thunder(ev.distance), ev.delay * 1000); };
          if (order[cur] !== slide) sc.pause();
          const d = demos[slide.id]; d && d.sceneReady && order[cur] === slide && d.sceneReady();
        }).catch((e) => { console.warn("3D fallback:", name, e); document.documentElement.dataset[name] = "fallback"; });
      } catch (e) { console.warn("3D fallback:", name, e); }
    } else if (scenes[name]) scenes[name].resume();
  }
  function pauseScenes(except) { Object.entries(scenes).forEach(([n, sc]) => { if (sc && n !== except) sc.pause(); }); }

  // ---------- navigation ----------
  function show(i, dir = 1) {
    i = Math.max(0, Math.min(order.length - 1, i));
    const prev = order[cur], next = order[i];
    if (prev && prev !== next) {
      prev.classList.remove("active");
      demos[prev.id] && demos[prev.id].leave && demos[prev.id].leave();
      if (prev.id === "s-open") sfx && sfx.rain(false);
      const v = prev.querySelector("video"); v && v.pause();
    }
    cur = i;
    next.classList.add("active");
    const gl = next.querySelector(".gl[data-scene]");
    pauseScenes(gl ? gl.dataset.scene : null);
    startScene(next);
    if (next.id === "s-open") sfx && sfx.rain(true);
    demos[next.id] && demos[next.id].enter && demos[next.id].enter(dir);
    // warm the next 3D scene so it is ready when we arrive
    const nx = order[i + 1];
    if (nx && nx.querySelector(".gl[data-scene]") && !QA) setTimeout(() => { if (order[cur] !== nx) { startScene(nx); const n = nx.querySelector(".gl").dataset.scene; scenes[n] && scenes[n].pause(); } }, 600);
    chrome();
    history.replaceState(null, "", `${location.search}#${i + 1}`);
  }
  function next() {
    const sl = order[cur], d = demos[sl.id];
    if (d && d.next && d.next()) return chrome();
    if (cur === main.length - 1) return;                   // the finale holds for questions
    if (cur === order.length - 1) return;
    show(cur + 1, 1);
  }
  function prev() {
    const sl = order[cur], d = demos[sl.id];
    if (d && d.prev && d.prev()) return chrome();
    if (cur === main.length) return show(main.length - 1, -1);
    if (cur > 0) show(cur - 1, -1);
  }

  // ---------- chrome: progress, counter, notes, presenter ----------
  const fmt = (sec) => `${String(Math.floor(sec / 60)).padStart(2, "0")}:${String(sec % 60).padStart(2, "0")}`;
  function chrome() {
    const sl = order[cur], inMain = cur < main.length;
    $("progress").firstElementChild.style.width = inMain ? `${(cur / (main.length - 1)) * 100}%` : "100%";
    $("counter").textContent = inMain ? `${cur + 1} / ${main.length}` : `резерва ${cur - main.length + 1} / ${appx.length}`;
    const notes = (sl.querySelector("aside.notes") || {}).textContent || "";
    $("notes").innerHTML = `<div class="meta">${cur + 1}. ${sl.dataset.title || ""}${sl.dataset.sec ? ` · ~${sl.dataset.sec} s` : ""}${sl.hasAttribute("data-interactive") ? " · интерактивен: R рестарт, S прескок" : ""}</div>${notes}`;
    $("pnotes").textContent = notes;
    const nx = order[cur + 1] && inMain && cur < main.length - 1 ? `следва: ${cur + 2}. ${order[cur + 1].dataset.title}` : "край на основната част";
    $("pnext").innerHTML = `<b>${cur + 1}. ${sl.dataset.title || ""}</b>${nx}`;
    let target = 0; for (let k = 0; k <= Math.min(cur, main.length - 1); k++) target += +(main[k].dataset.sec || 0);
    $("pslide").textContent = `план до края на слайда: ${fmt(target)}`;
  }
  setInterval(() => { $("pclock").textContent = fmt(Math.floor((Date.now() - t0) / 1000)); }, 500);
  let toastT = 0;
  function toast(msg) { const t = $("toast"); t.textContent = msg; t.classList.add("on"); clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove("on"), 1800); }

  // ---------- overview ----------
  function buildOverview() {
    const ov = $("overview");
    ov.innerHTML = "";
    order.forEach((sl, i) => {
      const th = document.createElement("div");
      th.className = "th" + (i === cur ? " cur" : "");
      const inner = document.createElement("div");
      inner.className = "inner";
      const cl = sl.cloneNode(true);
      cl.removeAttribute("id");
      cl.querySelectorAll("[id]").forEach((e) => e.removeAttribute("id"));
      cl.classList.add("active");
      cl.querySelectorAll(".gl").forEach((g) => g.classList.remove("live"));
      cl.querySelectorAll("canvas").forEach((c) => c.remove());
      cl.querySelectorAll("video").forEach((v) => { v.removeAttribute("src"); v.preload = "none"; });
      inner.appendChild(cl);
      th.appendChild(inner);
      const lbl = document.createElement("span");
      lbl.className = "lbl";
      lbl.textContent = `${i + 1}. ${sl.dataset.title}`;
      th.appendChild(lbl);
      th.addEventListener("click", () => { document.body.classList.remove("overview"); show(i, 1); });
      ov.appendChild(th);
      requestAnimationFrame(() => { inner.style.transform = `scale(${th.clientWidth / 1920})`; });
    });
  }

  // ---------- input ----------
  document.addEventListener("keydown", (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const k = e.key, body = document.body;
    if (e.target && /INPUT|TEXTAREA/.test(e.target.tagName) && !/Arrow|PageUp|PageDown/.test(k)) return;
    if (jumpBuf !== null) {
      if (/^[0-9]$/.test(k)) { jumpBuf += k; $("jump").textContent = `към слайд ${jumpBuf}…`; return; }
      if (k === "Backspace") { jumpBuf = jumpBuf.slice(0, -1); $("jump").textContent = `към слайд ${jumpBuf}…`; return; }
      if (k === "Enter") { const n = +jumpBuf - 1; jumpBuf = null; $("jump").style.display = "none"; if (n >= 0 && n < order.length) show(n, 1); return; }
      jumpBuf = null; $("jump").style.display = "none";
      if (k === "Escape") return;
    }
    if (k === "Escape") { body.classList.remove("overview", "show-notes", "help"); return; }
    if (body.classList.contains("overview")) { if (k === "o" || k === "O") body.classList.remove("overview"); return; }
    const d = demos[order[cur].id];
    if (d && d.key && d.key(k)) { e.preventDefault(); return chrome(); }
    switch (k) {
      case "ArrowRight": case "PageDown": case " ": case "ArrowDown": e.preventDefault(); next(); break;
      case "ArrowLeft": case "PageUp": case "ArrowUp": e.preventDefault(); prev(); break;
      case "Home": show(0, 1); break;
      case "End": show(main.length - 1, 1); break;
      case "g": case "G": jumpBuf = ""; $("jump").textContent = "към слайд …"; $("jump").style.display = "block"; break;
      case "r": case "R": if (d && d.reset) { d.reset(); toast("Демонстрацията започва отначало"); } break;
      case "s": case "S": if (d && d.skip) { d.skip(); toast("Прескочено до края"); } break;
      case "m": case "M": { const on = sfx && sfx.toggle(); if (on && order[cur].id === "s-open") sfx.rain(true); toast(on ? "Звук: включен" : "Звук: изключен"); break; }
      case "f": case "F": document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen().catch(() => {}); break;
      case "n": case "N": body.classList.toggle("show-notes"); break;
      case "p": case "P": body.classList.toggle("presenter"); setTimeout(scale, 50); break;
      case "o": case "O": buildOverview(); body.classList.add("overview"); break;
      case "t": case "T": t0 = Date.now(); toast("Часовникът е нулиран"); break;
      case "h": case "H": case "?": body.classList.toggle("help"); break;
    }
  });
  // a click advances only on quiet slides; on interactive slides it only acts on objects. Drags never advance.
  let down = null;
  stage.addEventListener("pointerdown", (e) => { down = { x: e.clientX, y: e.clientY }; });
  stage.addEventListener("click", (e) => {
    if (document.body.classList.contains("overview")) return;
    if (down && Math.hypot(e.clientX - down.x, e.clientY - down.y) > 6) return;
    const sl = order[cur];
    if (sl.hasAttribute("data-interactive")) return;
    if (e.target.closest("button, a, video, input, .gl")) return;
    next();
  });
  $("snd").addEventListener("click", () => { const on = sfx && sfx.toggle(); if (on && order[cur].id === "s-open") sfx.rain(true); toast(on ? "Звук: включен" : "Звук: изключен"); });
  window.addEventListener("resize", scale);
  document.addEventListener("fullscreenchange", () => setTimeout(scale, 60));

  // trailer subtitles (Bulgarian; <track> cannot load from file://)
  const CUES = [[1.9, 8.06, "Преди точно осемнайсет години, в тази нощ, траулерът „Мери Елън“ се разби в скалите под този фар."], [20.1, 22.83, "Разследването реши, че вината е на капитана ѝ."], [23.2, 25.4, "В дневника на фара пишеше, че светлината е горяла."], [25.7, 28.67, "Знам какво пишеше в дневника… Аз го написах."], [30.9, 34.13, "Тази нощ: същата буря. Същият канал."], [35.9, 39.72, "И някой там, в морето, се обажда като „Мери Елън“."], [61.2, 64.02, "До разсъмване от Сторноуей ще поискат доклада ми."], [65.5, 68.48, "Един ред в една книга. Само толкова е било винаги."]];
  const tr = $("a-trailer");
  if (tr) { const v = tr.querySelector("video"), cue = tr.querySelector(".cue"); v.addEventListener("timeupdate", () => { const c = CUES.find(([a, b]) => v.currentTime >= a && v.currentTime <= b); cue.textContent = c ? c[2] : ""; }); }

  // ---------- start ----------
  Object.entries(demos).forEach(([id, d]) => { const s = $(id); s && d.init && d.init(s); });
  scale();
  const m = /^#(\d+)/.exec(location.hash);
  show(m ? +m[1] - 1 : 0, 1);
  window.LLDeck = { show, next, prev, order, main, toast, scenes, get cur() { return cur; }, demos };
})();
