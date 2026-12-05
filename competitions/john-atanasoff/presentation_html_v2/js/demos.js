// THE LAST LIGHT deck V2: the interactive slides. Each demo: enter(dir) / leave() / next() / prev() / reset() / skip() / key(k).
// next() and prev() return true when they consumed the press (a beat inside the slide), false to let the deck move on.
// Every line of dialogue and every code excerpt below comes from the game (projects/games/last_light/godot); the dialogue is
// shown in Daniel's Bulgarian translation (the game itself is in English).
(function () {
  "use strict";
  const QA = new URLSearchParams(location.search).has("qa");
  const $ = (id) => document.getElementById(id);
  const sfx = () => window.LLSfx || { static() {}, squelch() {}, thunder() {}, rain() {}, clack() {}, hum() {}, crank() {} };
  const State = (window.LLState = window.LLState || { choice: null });
  const timers = new Set();
  const later = (fn, ms) => { const t = setTimeout(() => { timers.delete(t); fn(); }, QA ? 0 : ms); timers.add(t); return t; };
  const clearAll = () => { timers.forEach(clearTimeout); timers.clear(); };
  const esc = (s) => s.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));

  // typewriter at the game's pace (dialogue_ui.gd: about 42 characters per second)
  function typer(el, text, cps, done) {
    let i = 0, dead = false, t = 0;
    const caret = '<span class="caret">▌</span>';
    function tick() {
      if (dead) return;
      i = Math.min(text.length, i + 1);
      el.innerHTML = esc(text.slice(0, i)) + (i < text.length ? caret : "");
      if (i < text.length) t = setTimeout(tick, 1000 / cps);
      else done && done();
    }
    if (QA) { el.textContent = text; setTimeout(() => done && done(), 0); return { get done() { return true; }, finish() {}, cancel() { dead = true; } }; }
    tick();
    return {
      get done() { return i >= text.length; },
      finish() { if (i < text.length) { clearTimeout(t); i = text.length - 1; tick(); } },
      cancel() { dead = true; clearTimeout(t); },
    };
  }

  // ---------- 2 · the radio call (ch3_notes_b, ch3.dlg:82-110) ----------
  const PORTRAIT = { morag: "assets/img/v2/morag_neutral.png", morag_w: "assets/img/v2/morag_worried.png", callum: "assets/img/v2/callum_neutral.png" };
  const WHO = {
    morag: ["Мораг Фрейзър", "БРЕГОВА ОХРАНА СТОРНОУЕЙ · радиооператор М. Фрейзър"],
    callum: ["Калъм", "ФАР НОРТ ПОЙНТ · К. Маккей, главен пазач"],
  };
  const CALL = [
    { who: "morag", p: "morag_w", t: "...Норт Пойнт! Калъм! Отговори ми!" },
    { who: "callum", p: "callum", t: "Падна главният прекъсвач. Тук съм. Светлината пак свети. Приемам." },
    { who: "morag", p: "morag_w", t: "Слава Богу. Калъм, чу ли какво казах?" },
    { who: "morag", p: "morag", t: "01:52. Без светлина. А в дневника на баща ти пише, че фарът е угаснал в 02:10. След като корабът се е разбил." },
    { who: "morag", p: "morag", t: "Осемнайсет минути, Калъм. Заради осемнайсет минути лепнаха вината на Аласдер Рос." },
  ];
  const CHOICES = [
    { k: "lie", t: "В дневника пише 02:10. Дневникът е верен.", flag: "lied_to_morag", rel: -2, lines: [95, 96, 97],
      reply: ["...Добре.", "Добре. Ще го запиша в моя дневник: „Норт Пойнт потвърждава дневника.“ Сторноуей, край."] },
    { k: "deflect", t: "Мораг, беше преди осемнайсет години. Какво значение има сега?", flag: "deflected_morag", rel: -1, lines: [101, 102, 103],
      reply: ["Има значение за шест вдовици в Ливърбърг. И за неговата. Има значение за дъщеря му. Има значение за мен, Калъм. Сторноуей, край."] },
    { k: "admit", t: "Бях там. Светлината беше угаснала, преди корабът да се разбие.", flag: "admitted_to_morag", rel: 2, lines: [106, 107, 108],
      reply: ["...О, Калъм.", "Не в ефир. Не сега. Като отмине бурята, ти и аз ще седнем на кухненската ми маса. Сторноуей слуша."] },
  ];
  State.CHOICES = CHOICES;

  const call = (() => {
    let phase = "idle", idx = 0, tw = null, queue = [], pick = null, slide = null;
    const dlg = () => $("call-dlg"), ch = () => $("call-choices");
    function show(line) {
      const d = dlg();
      d.classList.add("on", "talk");
      $("call-portrait").src = PORTRAIT[line.p];
      $("call-who").textContent = WHO[line.who][0];
      $("call-who").classList.toggle("callum", line.who === "callum");
      $("call-id").textContent = WHO[line.who][1];
      $("call-status").textContent = line.who === "callum" ? "Предаване…" : "Приемане";
      $("call-vhf").classList.toggle("tx", line.who === "callum");
      sfx().squelch();
      tw && tw.cancel();
      tw = typer($("call-line"), line.t, 42, () => { d.classList.remove("talk"); later(advance, 900 + line.t.length * 22); });
    }
    function advance() {
      if (phase === "line") { idx++; if (idx < CALL.length) show(CALL[idx]); else choices(); }
      else if (phase === "reply") { idx++; if (idx < queue.length) show(queue[idx]); else memory(); }
    }
    function choices() {
      phase = "choices";
      dlg().classList.remove("talk");
      $("call-status").textContent = "Чака отговор";
      const c = ch();
      c.innerHTML = CHOICES.map((o, i) => `<button data-i="${i}"><b>${i + 1}</b><span>${o.t}</span></button>`).join("");
      c.querySelectorAll("button").forEach((b) => b.addEventListener("click", (e) => { e.stopPropagation(); choose(+b.dataset.i); }));
      requestAnimationFrame(() => c.classList.add("on"));
    }
    function choose(i) {
      if (phase !== "choices") return;
      pick = CHOICES[i];
      State.choice = pick.k;
      ch().querySelectorAll("button").forEach((b, j) => b.classList.add(j === i ? "picked" : "dropped"));
      phase = "reply"; idx = 0;
      queue = [{ who: "callum", p: "callum", t: pick.t }].concat(pick.reply.map((t) => ({ who: "morag", p: "morag", t })));
      later(() => { ch().classList.remove("on"); show(queue[0]); }, 450);
    }
    function memory() {
      phase = "memory";
      dlg().classList.remove("talk");
      $("call-status").textContent = "Сторноуей, край";
      const sign = pick.rel > 0 ? "+" : "";
      $("call-mem-code").innerHTML = `<span class="k">! set</span> ${pick.flag}=1\n<span class="k">! add</span> rel.morag ${pick.rel}`;
      $("call-mem-rel").textContent = sign + pick.rel;
      $("call-memory").classList.add("on");
      const bar = document.querySelector("#call-memory .bar i");
      bar.style.left = "calc(50% - 3px)";
      later(() => { bar.style.left = `calc(${50 + (pick.rel / 3) * 50}% - 3px)`; }, 60);
    }
    function start() {
      if (phase !== "idle") return;
      slide.classList.add("live");
      phase = "line"; idx = 0;
      sfx().static(0.9, 0.24);
      later(() => show(CALL[0]), 650);
    }
    function reset() {
      clearAll(); tw && tw.cancel(); tw = null;
      phase = "idle"; idx = 0; pick = null; queue = [];
      slide.classList.remove("live");
      dlg().classList.remove("on", "talk");
      ch().classList.remove("on", "pulse"); ch().innerHTML = "";
      $("call-memory").classList.remove("on");
      $("call-line").textContent = "";
      $("call-status").textContent = "Готово";
    }
    function finishedState(k) {
      reset();
      pick = CHOICES.find((o) => o.k === k) || CHOICES[2];
      State.choice = pick.k;
      slide.classList.add("live");
      queue = [{ who: "morag", p: "morag", t: pick.reply[pick.reply.length - 1] }];
      phase = "reply"; idx = queue.length;
      const d = dlg(); d.classList.add("on");
      $("call-portrait").src = PORTRAIT.morag; $("call-who").textContent = WHO.morag[0]; $("call-who").classList.remove("callum");
      $("call-id").textContent = WHO.morag[1]; $("call-line").textContent = queue[0].t;
      memory();
    }
    return {
      init(s) {
        slide = s;
        $("call-radio").addEventListener("click", (e) => { e.stopPropagation(); start(); });
      },
      enter(dir) { if (State.choice && dir < 0) finishedState(State.choice); else if (!State.choice || phase === "idle") reset(); },
      leave() { clearAll(); tw && tw.cancel(); dlg().classList.remove("talk"); },
      next() {
        if (phase === "idle") { start(); return true; }
        if (phase === "line" || phase === "reply") {
          if (tw && !tw.done) { tw.finish(); return true; }
          clearAll(); advance(); return true;
        }
        if (phase === "choices") { ch().classList.remove("pulse"); void ch().offsetWidth; ch().classList.add("pulse"); window.LLDeck && LLDeck.toast("Изберете отговор: 1, 2 или 3"); return true; }
        return false;
      },
      prev() { if (phase !== "idle") { reset(); State.choice = null; return true; } return false; },
      key(k) { if (phase === "choices" && /^[1-3]$/.test(k)) { choose(+k - 1); return true; } return false; },
      reset() { reset(); State.choice = null; },
      skip() { finishedState(State.choice || "admit"); },
    };
  })();

  // ---------- 3 · why a game: the constellation ----------
  const why = (() => {
    let beat = 0, s = null;
    function apply() {
      [1, 2, 3].forEach((n) => {
        s.querySelector(`.n${n}`).classList.toggle("on", beat >= n && beat < 4 ? beat === n : false);
        s.querySelector(`.p${n}`).classList.toggle("on", beat === n);
        $(`why-l${n}`).classList.toggle("on", beat >= n);
      });
      s.querySelector(".n4").classList.toggle("on", beat >= 4);
      $("why-l4").classList.toggle("on", beat >= 4);
      s.querySelector(".core").classList.toggle("on", beat >= 4);
      s.querySelector(".why-end").classList.toggle("on", beat >= 4);
    }
    return {
      init(sl) {
        s = sl;
        s.querySelectorAll("button.node").forEach((b) => b.addEventListener("click", (e) => { e.stopPropagation(); beat = +b.dataset.node; apply(); }));
      },
      enter(dir) { beat = dir < 0 ? 4 : 0; apply(); },
      next() { if (beat < 4) { beat++; apply(); return true; } return false; },
      prev() { if (beat > 0) { beat--; apply(); return true; } return false; },
      reset() { beat = 0; apply(); }, skip() { beat = 4; apply(); }, leave() {}, key() { return false; },
    };
  })();

  // ---------- 4 · systems: fuel → generator → battery → radio → story (keeper_sim.gd, story_director.gd) ----------
  const sys = (() => {
    const SPEED = 12, RATE = 1.6, CRANK = 1.5;           // keeper_config.gd: charge_rate 1.6 %/s, crank_time 1.5 s
    let s = null, st, raf = 0, lastT = 0;
    const fresh = () => ({ valve: false, gen: "off", charge: false, batt: 0, main: true, tripped: false, restored: false, img: 0, crankT: 0 });
    st = fresh();
    const radioOn = () => st.main && st.batt > 0;        // radio_on() = powered() = main_breaker and battery > 0
    function setImg(n) { st.img = n; s.querySelectorAll(".sys-view .st").forEach((im) => im.classList.toggle("on", +im.dataset.st === n)); }
    function node(n, on, txt, off) { const li = s.querySelector(`.chain li[data-n="${n}"]`); li.classList.toggle("on", !!on); li.classList.toggle("off", !!off); li.querySelector("span").textContent = txt; }
    function render() {
      const r = radioOn();
      node("fuel", st.valve, st.valve ? "кранът е отворен" : "кранът е затворен");
      node("gen", st.gen === "running", st.gen === "running" ? (st.charge ? "работи и зарежда" : "работи") : st.gen === "cranking" ? "пали…" : "спрян");
      node("batt", st.batt > 0, `${Math.floor(st.batt)} %${st.charge && st.gen === "running" && st.batt < 100 ? " · зарежда" : ""}`);
      node("radio", r, r ? "на линия" : st.batt > 0 && !st.main ? "MAIN е паднал" : "мълчи", st.tripped && !st.main);
      node("story", r && st.batt >= 20, r && st.batt >= 20 ? "Мораг вика по радиото" : st.tripped && !st.main ? "чака: _radio_wait" : "чака", st.tripped && !st.main);
      $("sys-batt").textContent = `${Math.floor(st.batt)} %`;
      $("sys-bar").style.width = `${st.batt}%`;
      $("sys-speed").textContent = st.charge && st.gen === "running" ? `+${RATE.toLocaleString("bg")} % в секунда · тук ×${SPEED}` : "";
      const acts = ["valve", "start", "charge", "trip"];
      const nextAct = !st.valve ? "valve" : st.gen === "off" ? "start" : !st.charge ? "charge" : st.batt >= 20 && !st.tripped ? "trip" : st.tripped && !st.restored ? "trip" : null;
      acts.forEach((a) => {
        const b = s.querySelector(`.ctl[data-act="${a}"]`);
        b.classList.toggle("next", a === nextAct);
        b.classList.toggle("done", (a === "valve" && st.valve) || (a === "start" && st.gen === "running") || (a === "charge" && st.charge) || (a === "trip" && st.restored));
      });
      s.querySelector('.ctl[data-act="trip"]').lastChild.textContent = st.tripped && !st.main ? "Вдигни MAIN" : "Изключи MAIN";
    }
    function cap(t) { $("sys-cap").textContent = t; }
    function loop(now) {
      const dt = Math.min(0.1, (now - lastT) / 1000); lastT = now;
      if (st.gen === "cranking") {
        st.crankT += dt;
        s.querySelector(".ctl[data-act=start] .crank em").style.width = `${Math.min(100, (st.crankT / CRANK) * 100)}%`;
        if (st.crankT >= CRANK) { st.gen = "running"; sfx().hum(true); setImg(1); cap("Генераторът работи. CHARGE още е изключен: батерията е празна."); }
      }
      if (st.gen === "running" && st.charge && st.batt < 100) st.batt = Math.min(100, st.batt + RATE * SPEED * dt);
      // the picture follows the state (so a jump with → shows the same frames as the slow path)
      if (st.main && st.gen === "running") {
        const want = st.batt >= 20 ? 4 : st.batt >= 8 ? 3 : st.batt > 0 ? 2 : 1;
        if (want > st.img) {
          setImg(want);
          if (want === 2) cap("CHARGE е включен: батерията се пълни. Щом има заряд, има ток.");
          if (want === 3) cap("Има ток: лампите светват, радиото оживява.");
          if (want === 4) { cap("Радиото е на линия. Чаканият разговор започва: „Норт Пойнт! Калъм!“"); sfx().squelch(); }
        }
      }
      render();
      raf = requestAnimationFrame(loop);
    }
    function act(a) {
      if (a === "valve" && !st.valve) { st.valve = true; sfx().clack(); cap("Горивният кран е отворен. Генераторът още е спрян."); }
      else if (a === "start") {
        if (!st.valve) { window.LLDeck && LLDeck.toast("Първо горивният кран: без гориво START не пали"); return; }
        if (st.gen === "off") { st.gen = "cranking"; st.crankT = 0; sfx().crank(CRANK); cap("START е задържан: двигателят се върти…"); }
      } else if (a === "charge") {
        if (st.gen !== "running") { window.LLDeck && LLDeck.toast("Първо генераторът трябва да работи"); return; }
        if (!st.charge) { st.charge = true; sfx().clack(); }
      } else if (a === "trip") {
        if (st.batt < 20) { window.LLDeck && LLDeck.toast("Първо пуснете тока"); return; }
        sfx().clack();
        if (st.main) { st.main = false; st.tripped = true; setImg(0); cap("MAIN падна, както в глава 3: радиото мълчи и историята чака."); }
        else { st.main = true; st.restored = true; setImg(4); cap("MAIN е вдигнат: радиото е на линия, разговорът продължава."); sfx().squelch(); }
      }
      render();
    }
    function nextPending() {
      if (!st.valve) return act("valve"), true;
      if (st.gen === "off") return act("start"), true;
      if (st.gen === "cranking") return true;
      if (!st.charge) return act("charge"), true;
      if (st.batt < 20) { st.batt = 20; return true; }
      if (!st.tripped) return act("trip"), true;
      if (!st.restored) return act("trip"), true;
      return false;
    }
    function reset() { st = fresh(); sfx().hum(false); setImg(0); cap("Станцията без ток. Батерията е на 0 %."); s.querySelector(".ctl[data-act=start] .crank em").style.width = "0"; render(); }
    function done() { st = Object.assign(fresh(), { valve: true, gen: "running", charge: true, batt: 100, tripped: true, restored: true }); setImg(4); cap("MAIN е вдигнат: радиото е на линия, разговорът продължава."); s.querySelector(".ctl[data-act=start] .crank em").style.width = "100%"; render(); }
    return {
      init(sl) { s = sl; s.querySelectorAll(".ctl").forEach((b) => b.addEventListener("click", (e) => { e.stopPropagation(); act(b.dataset.act); })); },
      enter(dir) { if (dir < 0) done(); else reset(); lastT = performance.now(); cancelAnimationFrame(raf); raf = requestAnimationFrame(loop); },
      leave() { cancelAnimationFrame(raf); sfx().hum(false); },
      next: nextPending,
      prev() { if (st.valve) { reset(); return true; } return false; },
      reset, skip: done, key() { return false; },
    };
  })();

  // ---------- 5 · evolution: matched-camera captures ----------
  const EVO = [
    { d: "3 ноември · прототип", t: "Поглед отгоре", x: "Пазиш лампата и водиш корабите. Работеше, но нямаше място за история. Още същия ден реших да започна отначало.", c: "fe0d387 · друга камера" },
    { d: "3 ноември · Blender", t: "Стаята, построена от код", x: "Стаята на пазача по мои референтни снимки. От тук нататък: една и съща камера, едно и също място.", c: "48becde · рендер от Blender" },
    { d: "4 ноември · Godot", t: "Първо лице", x: "Стаята оживява в играта: буря, дъжд по стъклата, радио и конзола.", c: "98c570e" },
    { d: "4 ноември · история", t: "Глави и диалози", x: "Кампания с разговори, меню, записи и звук. Стените още са временни.", c: "51cc8b9" },
    { d: "4 ноември · материали", t: "Светлината на 1971 г.", x: "Периодни материали, CC0 текстури, дъжд по стъклото, светлина от лампите.", c: "2559508" },
    { d: "21 ноември · издание", t: "v1.0.0", x: "Шест глави, 97 разговора, четири края. Всеки предмет в стаята е на мястото си.", c: "e23ebcd · издание R7" },
  ];
  const evo = (() => {
    let s = null, beat = 0, lastPicked = 2, dragging = false;
    function apply() {
      const cmp = beat === 6;
      const v = cmp ? 5 : beat;
      s.querySelectorAll(".evo-stage .ev").forEach((im) => im.classList.toggle("on", +im.dataset.v === v));
      s.querySelectorAll(".evo-axis button").forEach((b) => b.classList.toggle("on", cmp ? b.dataset.v === "cmp" : +b.dataset.v === beat));
      const c = $("evo-cmp");
      c.classList.toggle("on", cmp);
      $("evo-card").classList.toggle("hide", cmp);
      if (cmp) {
        const left = lastPicked >= 1 && lastPicked <= 4 ? lastPicked : 2;
        $("evo-cmp-img").src = s.querySelector(`.ev[data-v="${left}"]`).src;
        c.querySelector(".cl").textContent = `${EVO[left].d.replace(" · ", " · ")}`;
        c.querySelector(".cr").textContent = EVO[5].d;
        c.style.setProperty("--x", "50%");
      } else {
        const e = EVO[beat];
        $("evo-d").textContent = e.d; $("evo-t").textContent = e.t; $("evo-x").textContent = e.x; $("evo-c").textContent = e.c;
        if (beat >= 1 && beat <= 4) lastPicked = beat;
      }
    }
    function drag(e) {
      const r = $("evo-cmp").getBoundingClientRect();
      const x = Math.max(0.02, Math.min(0.98, (e.clientX - r.left) / r.width));
      $("evo-cmp").style.setProperty("--x", `${x * 100}%`);
    }
    return {
      init(sl) {
        s = sl;
        s.querySelectorAll(".evo-axis button").forEach((b) => b.addEventListener("click", (e) => { e.stopPropagation(); beat = b.dataset.v === "cmp" ? 6 : +b.dataset.v; apply(); }));
        const c = $("evo-cmp");
        c.addEventListener("pointerdown", (e) => { e.stopPropagation(); dragging = true; c.setPointerCapture(e.pointerId); drag(e); });
        c.addEventListener("pointermove", (e) => dragging && drag(e));
        c.addEventListener("pointerup", () => { dragging = false; });
        c.addEventListener("click", (e) => e.stopPropagation());
      },
      enter(dir) { beat = dir < 0 ? 6 : 0; apply(); },
      next() { if (beat < 6) { beat++; apply(); return true; } return false; },
      prev() { if (beat > 0) { beat--; apply(); return true; } return false; },
      reset() { beat = 0; apply(); }, skip() { beat = 6; apply(); }, leave() {}, key() { return false; },
    };
  })();

  // ---------- 6 · method ----------
  const CC = '<span class="t"><img src="assets/img/logos/claude_symbol.svg" alt="">Claude Code<small></small></span>';
  const GPT = '<span class="t"><img src="assets/img/logos/chatgpt.svg" alt="">ChatGPT<small></small></span>';
  const tool = (html, note) => html.replace("<small></small>", `<small>${note}</small>`);
  const METHOD = [
    null,
    { role: "Историята, героите, светът и правилата на играта.", tools: '<span class="t">Мои решения<small>без AI</small></span>', ex: "Изхвърлих първия прототип с поглед отгоре още в деня, в който го направих, и избрах първо лице." },
    { role: "Подбрах референтни снимки и описах стаята, темпото и системите в дизайн документи.", tools: '<span class="t">Документи<small>DESIGN.md · NARRATIVE.md · REFERENCE_SPEC.md</small></span>', ex: "Стаята е възстановена по моите референтни изображения: всеки предмет има място и мярка в spec.py." },
    { role: "Описвам задачата и критериите за приемане. Проверявам всяка промяна.", tools: tool(CC, "GDScript и Blender скриптове") + tool(GPT, "портретите и панелите на финалите"), ex: "Радиото, стаята и фарът са построени от Python скриптове; логиката на играта е в 80 файла GDScript." },
    { role: "Пускам тестовете, гледам кадрите от играта и я играя сам.", tools: '<span class="t">Godot · Blender<small>тестове, ботове, автоматични кадри</small></span>', ex: "story_test минава по 382 пътя през диалозите; ботове изиграват цели нощи." },
    { role: "Приемам или връщам. Всяко важно решение е записано в DECISIONS.md.", tools: '<span class="t">DECISIONS.md<small>записани решения с дати</small></span>', ex: "На 19 ноември отхвърлих нов ефект на мъгла: при буря скриваше морето и корабите (Q22)." },
  ];
  const method = (() => {
    let s = null, beat = 0;
    function apply() {
      s.querySelectorAll(".stg").forEach((b) => { const g = +b.dataset.g; b.classList.toggle("on", g === beat); b.classList.toggle("seen", g < beat); });
      s.classList.toggle("looped", beat >= 5);
      const p = $("m-panel");
      if (!beat) { p.classList.remove("on"); return; }
      const m = METHOD[beat];
      $("m-role").textContent = m.role; $("m-tools").innerHTML = m.tools; $("m-ex").textContent = m.ex;
      p.classList.add("on");
    }
    return {
      init(sl) { s = sl; s.querySelectorAll(".stg").forEach((b) => b.addEventListener("click", (e) => { e.stopPropagation(); beat = +b.dataset.g; apply(); })); },
      enter(dir) { beat = dir < 0 ? 5 : 0; apply(); },
      next() { if (beat < 5) { beat++; apply(); return true; } return false; },
      prev() { if (beat > 0) { beat--; apply(); return true; } return false; },
      reset() { beat = 0; apply(); }, skip() { beat = 5; apply(); }, leave() {}, key() { return false; },
    };
  })();

  // ---------- 7 · the radio model: textured → triangles → next (never back to textured going forward) ----------
  const model = (() => {
    let s = null, beat = 0, raf = 0;
    const TRIS_FALLBACK = 2870;                          // radio.glb V2 (radio_glb.py): whole parts, closed case
    function countUp(el, to) {
      cancelAnimationFrame(raf);
      if (QA) { el.textContent = grp(to); return; }
      const t0 = performance.now();
      const f = (now) => { const k = Math.min(1, (now - t0) / 1100); el.textContent = grp(Math.round(to * (1 - Math.pow(1 - k, 3)))); if (k < 1) raf = requestAnimationFrame(f); };
      raf = requestAnimationFrame(f);
    }
    function apply() {
      const sc = window.LLDeck && LLDeck.scenes.radio;
      sc && sc.setMode(beat === 1 ? "wire" : "textured");
      s.classList.toggle("wire", beat === 1);
      if (beat === 1) {
        const n = sc ? sc.tris : TRIS_FALLBACK;
        countUp($("m-tri-n"), n);
        $("m-parts").textContent = `${sc ? sc.parts : 13} обекта: кутия, панел, копчета, лампи, стрелка, дръжки. Същата геометрия, само като мрежа.`;
      }
    }
    return {
      init(sl) { s = sl; },
      enter(dir) { beat = dir < 0 ? 1 : 0; apply(); },
      sceneReady() { apply(); },
      next() { if (beat < 1) { beat = 1; apply(); return true; } return false; },
      prev() { if (beat > 0) { beat = 0; apply(); return true; } return false; },
      key(k) { if (k === "w" || k === "W") { beat = beat ? 0 : 1; apply(); return true; } return false; },
      reset() { beat = 0; apply(); }, skip() { beat = 1; apply(); }, leave() {},
    };
  })();

  // ---------- 8 · code explorer: real excerpts, live behaviour ----------
  // one pass, so a later rule never re-reads markup an earlier rule wrote
  const TOK = /(#.*$)|("[^"]*")|\b(func|var|if|else|return|for|in|and|not|match|const)\b|(\b\d+(?:\.\d+)?\b)/gm;
  const HL = (src) => esc(src).replace(TOK, (m, c, s, k, n) =>
    c ? `<span class="c">${c}</span>` : s ? `<span class="s">${s}</span>` : k ? `<span class="k">${k}</span>` : `<span class="n">${n}</span>`);
  const grp = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, " ");   // 2 870, 27 310 (Bulgarian thin grouping)
  window.LLfmt = grp;
  function codeRows(blocks) {
    return blocks.map((b) => (b.title ? `<span class="blk">${b.title}</span>` : "") + b.rows.map(([n, src]) => `<span class="row" data-ln="${b.id}:${n}"><span class="ln">${n}</span>${HL(src)}</span>`).join("")).join("");
  }
  const garble = (text, storm) => {                     // keeper_sim.gd:901-910, _incoming(), ported line for line
    const p = 0.3 * storm;                              // cfg.static_word_prob (0.3) * storm
    const words = text.split(" ");
    for (let i = 0; i < words.length; i++) if (i > 1 && Math.random() < p) words[i] = "—";
    return words;
  };
  const SHIP = "Kittiwake. Изгубихме светлината ви, Норт Пойнт! Нищо не се вижда тук.";   // keeper_sim.gd:732, in translation
  const ENDS = { correction: "Поправка", heard_together: "Изслушани заедно", nothing_to_report: "Нищо за докладване", light_exhibited: "Светлината светеше цяла нощ" };
  const DAWN = {
    lie: "В един и половина ми каза, че дневникът е верен. Няма да го спомена в ефир.",
    deflect: "Попита какво значение има след осемнайсет години. Е, вече знаеш.",
    admit: "Ти пръв ми каза. На тъмно, с полумъртвата станция. Ще го запомня.",
  };
  const DAWN_LN = { lie: 111, deflect: 112, admit: 113 };
  State.DAWN = DAWN;

  const code = (() => {
    let s = null, tab = 0, sub = 0, storm = 0.25, ends = { truth: true, saved: true };
    const BEATS = [[0, 1], [0, 2], [0, 3], [0, 4], [1, 0], [1, 1], [2, 0], [2, 1], [3, 0], [3, 1]];
    let bi = 0;
    const live = () => $("code-live");
    function hl(keys) { s.querySelectorAll(".codepane .row").forEach((r) => r.classList.toggle("hl", keys.includes(r.dataset.ln))); }

    function tab0() {
      const pick = (State.CHOICES || []).find((o) => o.k === (State.choice || "admit"));
      $("code-file").textContent = "data/story/ch3.dlg → scripts/story/story_state.gd → data/story/ch6.dlg";
      $("code-src").innerHTML = codeRows([
        { id: "ch3", title: "ch3.dlg · вашият отговор", rows: [[pick.lines[0], `= ${pick.k}`], [pick.lines[1], `! set ${pick.flag}=1`], [pick.lines[2], `! add rel.morag ${pick.rel}`]] },
        { id: "st", title: "story_state.gd · apply_action()", rows: [[166, '"add":'], [167, "    var key: String = args[0]"], [168, "    var amt := int(args[1]) if args.size() > 1 else 1"], [169, '    if key.begins_with("rel."):'], [170, "        var who := key.substr(4)"], [171, "        rel[who] = clampi(rel.get(who, 0) + amt, -3, 3)"]] },
        { id: "ch6", title: "ch6.dlg · разсъмване, ако Калъм каже истината", rows: [[DAWN_LN[pick.k], `[if has_flag("${pick.flag}")] MORAG: …`], [116, '[if relation("morag") >= 2] MORAG: Kitchen table, Callum. …']] },
      ]);
      const quote = State.choice ? pick.t : `${pick.t} (по подразбиране)`;
      const relTo = Math.max(-3, Math.min(3, pick.rel));
      live().innerHTML = `<p class="lt">Вашият отговор на радиото</p><p class="q">„${esc(quote)}“</p>
        <div class="step" data-s="1"><span class="n">1</span><span>Флагът <code>${pick.flag}</code> се записва в StoryState.</span></div>
        <div class="step" data-s="2"><span class="n">2</span><span style="flex:1">Отношението с Мораг: 0 → ${relTo > 0 ? "+" : ""}${relTo}, винаги между −3 и +3.<div class="relbar"><i style="left:50%"></i></div><div class="relticks"><span>−3</span><span>0</span><span>+3</span></div></span></div>
        <div class="step" data-s="3"><span class="n">3</span><span>Автоматичният запис го пази в JSON при всяка нова сцена.</span></div>
        <div class="step" data-s="4"><span class="n">4</span><span>На разсъмване Мораг: <em>„${esc(DAWN[pick.k])}“</em></span></div>`;
      const steps = () => {
        live().querySelectorAll(".step").forEach((e) => e.classList.toggle("on", +e.dataset.s <= sub));
        const bar = live().querySelector(".relbar i");
        if (bar) bar.style.left = sub >= 2 ? `${50 + (relTo / 3) * 50}%` : "50%";
        hl(sub === 1 ? [`ch3:${pick.lines[1]}`] : sub === 2 ? [`ch3:${pick.lines[2]}`, "st:169", "st:170", "st:171"] : sub === 3 ? [] : sub >= 4 ? [`ch6:${DAWN_LN[pick.k]}`, ...(pick.rel >= 2 ? ["ch6:116"] : [])] : [`ch3:${pick.lines[0]}`]);
      };
      return steps;
    }
    function tab1() {
      $("code-file").textContent = "scripts/core/keeper_sim.gd · _incoming()";
      $("code-src").innerHTML = codeRows([{ id: "ks", rows: [
        [901, "func _incoming(s: FleetShip, text: String, kind: String, force_static := false, clear := false) -> Dictionary:"],
        [902, "    var shown := text"], [903, "    if not clear:"], [904, "        var p := cfg.static_word_prob * storm * (1.5 if force_static else 1.0)"],
        [905, '        var words := text.split(" ")'], [906, "        for i in words.size():"], [907, "            if i > 1 and rng.randf() < p:"],
        [908, '                words[i] = "—"'], [909, '        shown = " ".join(words)'], [910, '    return {"type": "radio", "from": s.name if s else "", "text": shown, "kind": kind}']] }]);
      live().innerHTML = `<p class="lt">Кораб по радиото, в буря</p>
        <label class="meta"><span>Буря</span><b id="g-storm"></b></label><input type="range" min="0" max="100" id="g-range">
        <div class="ship" id="g-ship"></div>
        <div class="meta"><span id="g-p"></span><span id="g-lost"></span></div>
        <button class="btn" id="g-roll">Ново предаване</button>`;
      const roll = () => {
        const words = garble(SHIP, storm);
        $("g-ship").innerHTML = words.map((w) => (w === "—" ? '<span class="gone">—</span>' : esc(w))).join(" ");
        $("g-storm").textContent = `${Math.round(storm * 100)} %`;
        $("g-p").textContent = `шанс да се изгуби всяка дума: ${(0.3 * storm * 100).toFixed(0)} %`;
        $("g-lost").textContent = `изгубени: ${words.filter((w) => w === "—").length}`;
        $("g-range").value = Math.round(storm * 100);
        hl(["ks:904", "ks:907", "ks:908"]);
      };
      $("g-range").addEventListener("input", (e) => { storm = e.target.value / 100; roll(); });
      $("g-roll").addEventListener("click", (e) => { e.stopPropagation(); roll(); sfx().static(0.4, 0.18); });
      live().addEventListener("click", (e) => e.stopPropagation());
      return () => { storm = sub ? 1.0 : 0.25; roll(); };
    }
    function tab2() {
      $("code-file").textContent = "scripts/core/keeper_sim.gd · _weather_step()";
      $("code-src").innerHTML = codeRows([{ id: "ks", rows: [
        [663, "func _weather_step(ev: Array) -> void:"], [664, "    if t >= _next_lightning:"],
        [665, "        var interval := lerpf(cfg.lightning_interval_calm, cfg.lightning_interval_storm, storm)"],
        [666, "        _next_lightning = t + interval * rng.randf_range(0.7, 1.3)"],
        [667, "        # the strike sits 400-900 m out and its thunder arrives at 343 m/s"],
        [669, "        var dist := lerpf(400.0, 900.0, (rng.randf_range(0.5, 2.5) - 0.5) / 2.0)"],
        [670, '        ev.append({"type": "lightning", "power": 0.5 + 0.5 * storm, "thunder_delay": dist / 343.0,'],
        [671, '            "distance": dist, "bearing": rng.randf_range(-PI * 0.6, PI * 0.6)})']] }]);
      live().innerHTML = `<p class="lt">Едно събитие: светкавица, после гръм</p>
        <div class="sky"><div class="flash" id="l-flash"></div><svg viewBox="0 0 724 250" preserveAspectRatio="none"><path class="boltp" id="l-bolt" d=""/><path class="tower" d="M332 250 L338 150 L334 150 L334 138 L356 138 L356 150 L352 150 L358 250 Z"/><path d="M0 238 Q180 226 362 236 T724 232 L724 250 L0 250Z" fill="#070B0C"/></svg></div>
        <div class="count" id="l-dist">0 <small>м до мълнията</small></div>
        <p class="thunder" id="l-th"></p>
        <div class="meta"><span>интервал при буря: lerp(40, 9, буря) s</span><span>звук: 343 m/s</span></div>
        <button class="btn" id="l-go">Мълния</button>`;
      let tm = [];
      const strike = () => {
        tm.forEach(clearTimeout); tm = [];
        const dist = 400 + Math.random() * 500, delay = dist / 343;
        let x = 120 + Math.random() * 480, y = 0, d = `M${x} 0`;
        while (y < 230) { y += 18 + Math.random() * 22; x += (Math.random() - 0.5) * 40; d += ` L${x.toFixed(0)} ${y.toFixed(0)}`; }
        $("l-bolt").setAttribute("d", d);
        const fl = $("l-flash"), bo = $("l-bolt");
        fl.animate([{ opacity: 0 }, { opacity: 0.55 }, { opacity: 0.05 }, { opacity: 0.3 }, { opacity: 0 }], { duration: 420, easing: "ease-out" });
        bo.animate([{ opacity: 0 }, { opacity: 1 }, { opacity: 0.2 }, { opacity: 0.8 }, { opacity: 0 }], { duration: 420 });
        $("l-dist").innerHTML = `${Math.round(dist)} <small>м до мълнията</small>`;
        const t0 = performance.now();
        const tick = () => {
          if (!$("l-th")) return;                        // the tab was switched while the thunder was on its way
          const left = delay - (performance.now() - t0) / 1000;
          if (left > 0) { $("l-th").textContent = `гръм след ${left.toFixed(1).replace(".", ",")} s`; tm.push(setTimeout(tick, 50)); }
          else { $("l-th").textContent = `гръм: ${delay.toFixed(2).replace(".", ",")} s след светкавицата`; sfx().thunder(dist); live().querySelector(".sky").animate([{ transform: "translateX(0)" }, { transform: "translateX(-3px)" }, { transform: "translateX(3px)" }, { transform: "none" }], { duration: 300 }); }
        };
        tick();
        hl(["ks:669", "ks:670"]);
      };
      $("l-go").addEventListener("click", (e) => { e.stopPropagation(); strike(); });
      return () => { if (sub >= 1 || !QA) strike(); };
    }
    function tab3() {
      $("code-file").textContent = "scripts/story/story_director.gd · compute_ending()";
      $("code-src").innerHTML = codeRows([{ id: "sd", rows: [
        [743, "## Which of the four endings this campaign reached (§15)."], [744, "func compute_ending() -> String:"],
        [745, '    var truth := state.has_flag("told_truth")'], [746, '    var through := state.saved("Iona Star")'],
        [747, "    if truth:"], [748, '        return "correction" if through else "heard_together"'],
        [749, '    return "nothing_to_report" if through else "light_exhibited"']] }]);
      live().innerHTML = `<p class="lt">Два въпроса, четири края</p>
        <div class="toggles"><button class="tg" id="e-t"><i></i>Калъм казва истината на разсъмване</button><button class="tg" id="e-s"><i></i>Корабът Iona Star оцелява</button></div>
        <div class="grid"><span></span><span class="h">Iona Star оцелява</span><span class="h">Iona Star загива</span>
          <span class="h">Истина</span><div class="cell" data-e="correction">${ENDS.correction}</div><div class="cell" data-e="heard_together">${ENDS.heard_together}</div>
          <span class="h">Мълчание</span><div class="cell" data-e="nothing_to_report">${ENDS.nothing_to_report}</div><div class="cell" data-e="light_exhibited">${ENDS.light_exhibited}</div></div>`;
      const show = () => {
        const e = ends.truth ? (ends.saved ? "correction" : "heard_together") : (ends.saved ? "nothing_to_report" : "light_exhibited");
        live().querySelectorAll(".cell").forEach((c) => c.classList.toggle("on", c.dataset.e === e));
        $("e-t").classList.toggle("on", ends.truth); $("e-s").classList.toggle("on", ends.saved);
        hl(ends.truth ? ["sd:745", "sd:746", "sd:747", "sd:748"] : ["sd:745", "sd:746", "sd:749"]);
      };
      $("e-t").addEventListener("click", (e) => { e.stopPropagation(); ends.truth = !ends.truth; show(); });
      $("e-s").addEventListener("click", (e) => { e.stopPropagation(); ends.saved = !ends.saved; show(); });
      return () => { ends = sub ? { truth: true, saved: false } : { truth: true, saved: true }; show(); };
    }
    const TABS = [tab0, tab1, tab2, tab3];
    let stepper = null;
    function open(t, sb) {
      if (t !== tab) { tab = t; stepper = null; }
      sub = sb;
      s.querySelectorAll(".tabs button").forEach((b) => b.classList.toggle("on", +b.dataset.tab === tab));
      if (!stepper) stepper = TABS[tab]();
      stepper();
    }
    function toBeat(i) { bi = Math.max(0, Math.min(BEATS.length - 1, i)); const [t, sb] = BEATS[bi]; open(t, sb); }
    return {
      init(sl) {
        s = sl;
        s.querySelectorAll(".tabs button").forEach((b) => b.addEventListener("click", (e) => { e.stopPropagation(); toBeat(BEATS.findIndex(([t]) => t === +b.dataset.tab)); }));
      },
      enter(dir) { tab = -1; toBeat(dir < 0 ? BEATS.length - 1 : 0); },
      next() { if (bi < BEATS.length - 1) { toBeat(bi + 1); return true; } return false; },
      prev() { if (bi > 0) { toBeat(bi - 1); return true; } return false; },
      key(k) { if (/^[1-4]$/.test(k)) { toBeat(BEATS.findIndex(([t]) => t === +k - 1)); return true; } return false; },
      reset() { tab = -1; toBeat(0); }, skip() { toBeat(BEATS.length - 1); }, leave() {},
    };
  })();

  // ---------- 9 · proof: count up, and a dialogue tree drawn behind ----------
  const proof = (() => {
    let s = null, raf = 0;
    function tree() {
      const svg = $("proof-tree");
      let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
      const out = [];
      function grow(x, y, depth, spread) {
        if (depth === 0) { out.push(`<circle class="leaf" cx="${x}" cy="${y}" r="3.2"/>`); return; }
        const n = depth > 4 ? 2 : 2 + Math.floor(rnd() * 2);
        for (let i = 0; i < n; i++) {
          const ny = y + (i - (n - 1) / 2) * spread, nx = x + 150 + rnd() * 30;
          out.push(`<path d="M${x} ${y} C ${x + 70} ${y}, ${nx - 70} ${ny}, ${nx} ${ny}"/>`);
          grow(nx, ny, depth - 1, spread / n * 1.05);
        }
        out.push(`<circle cx="${x}" cy="${y}" r="4"/>`);
      }
      grow(110, 800, 6, 120);
      svg.innerHTML = `<g opacity=".55">${out.join("")}</g>`;
    }
    function count() {
      cancelAnimationFrame(raf);
      const els = s.querySelectorAll(".count");
      if (QA) { els.forEach((e) => (e.textContent = grp(+e.dataset.to))); return; }
      const t0 = performance.now();
      const f = (now) => {
        const k = Math.min(1, (now - t0) / 1400), e = 1 - Math.pow(1 - k, 3);
        els.forEach((el) => (el.textContent = grp(Math.round(+el.dataset.to * e))));
        if (k < 1) raf = requestAnimationFrame(f);
      };
      raf = requestAnimationFrame(f);
    }
    return {
      init(sl) { s = sl; tree(); },
      enter() { count(); }, leave() {}, next() { return false; }, prev() { return false; }, reset() { count(); }, skip() {}, key() { return false; },
    };
  })();

  // ---------- 10 · gameplay montage ----------
  const clip = (() => {
    let s = null, v = null, idle = 0;
    const fmt = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}`;
    function ui() {
      s.classList.toggle("playing", !v.paused);
      $("clip-prog").style.width = `${(v.currentTime / (v.duration || 25)) * 100}%`;
      $("clip-time").textContent = `${fmt(v.currentTime)} / ${fmt(v.duration || 25)}`;
      const chips = [...s.querySelectorAll(".chips button")];
      chips.forEach((b, i) => b.classList.toggle("on", v.currentTime >= +b.dataset.t && (i === chips.length - 1 || v.currentTime < +chips[i + 1].dataset.t)));
    }
    function wake() { s.classList.remove("idle"); clearTimeout(idle); idle = setTimeout(() => s.classList.add("idle"), 2500); }
    const play = () => { v.play().catch(() => {}); wake(); };
    return {
      init(sl) {
        s = sl; v = $("clip");
        ["timeupdate", "play", "pause", "ended", "loadedmetadata"].forEach((e) => v.addEventListener(e, ui));
        $("clip-pp").addEventListener("click", (e) => { e.stopPropagation(); v.paused ? play() : v.pause(); });
        v.addEventListener("click", (e) => { e.stopPropagation(); v.paused ? play() : v.pause(); });
        s.querySelectorAll(".chips button").forEach((b) => b.addEventListener("click", (e) => { e.stopPropagation(); v.currentTime = +b.dataset.t; play(); }));
        $("clip-scrub").addEventListener("click", (e) => { e.stopPropagation(); const r = e.currentTarget.getBoundingClientRect(); v.currentTime = ((e.clientX - r.left) / r.width) * (v.duration || 25); ui(); });
        s.addEventListener("pointermove", wake);
      },
      enter() { v.pause(); v.currentTime = 1.2; ui(); },   // 1.2 s: the first frame with the tower (0 s is black)
      leave() { v.pause(); },
      next() { if (v.paused && !v.ended) { play(); return true; } return false; },
      prev() { if (!v.paused || v.currentTime > 1.5) { v.pause(); v.currentTime = 1.2; ui(); return true; } return false; },
      reset() { v.pause(); v.currentTime = 1.2; ui(); }, skip() { v.pause(); v.currentTime = Math.max(0, (v.duration || 25) - 0.1); ui(); },
      key(k) { if (k === "k" || k === "K") { v.paused ? play() : v.pause(); return true; } return false; },
    };
  })();

  // ---------- 12 · finale: the answer comes back at dawn ----------
  const fin = (() => {
    let s = null, tw = null, revealed = false;
    const tail = { lie: "Сторноуей, край.", deflect: "Сторноуей, край.", admit: "Кухненската маса, Калъм. Ще сложа чайника. Сторноуей, край." };
    function text() {
      const k = State.choice || "admit";
      return `Приех и записах. Всяка дума. ${DAWN[k]} ${tail[k]}`;
    }
    function reveal() { revealed = true; s.classList.add("reveal"); }
    return {
      init(sl) { s = sl; },
      enter() {
        clearAll(); tw && tw.cancel(); revealed = false; s.classList.remove("reveal");
        $("fin-ctx").textContent = State.choice ? "Калъм казва истината. Мораг помни какво ѝ отговорихте през нощта:" : "Калъм казва истината. Мораг помни какво ѝ е казал през нощта:";
        $("fin-line").textContent = ""; $("fin-dlg").classList.add("on");
        later(() => { sfx().squelch(); tw = typer($("fin-line"), text(), 40, () => later(reveal, 1200)); }, 1300);
      },
      leave() { clearAll(); tw && tw.cancel(); },
      next() { if (!revealed) { clearAll(); if (tw) tw.finish(); else $("fin-line").textContent = text(); reveal(); return true; } return false; },
      prev() { return false; },
      reset() { this.enter(); }, skip() { this.next(); }, key() { return false; },
    };
  })();

  window.LLDemos = { "s-call": call, "s-why": why, "s-sys": sys, "s-evo": evo, "s-method": method, "s-model": model, "s-code": code, "s-proof": proof, "s-clip": clip, "s-final": fin };
})();
