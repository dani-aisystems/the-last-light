// THE LAST LIGHT deck V2: synthesised sound (WebAudio only, no files, works offline). Silent until M is pressed.
// Radio static and squelch, thunder (brown noise through a falling low-pass), rain bed, breaker clack, generator hum.
(function () {
  "use strict";
  let ctx = null, master = null, enabled = false, rainNode = null, humNode = null;
  function ac() {
    if (!ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      ctx = new AC();
      master = ctx.createGain();
      master.gain.value = 0.9;
      master.connect(ctx.destination);
    }
    if (ctx.state === "suspended") ctx.resume();
    return ctx;
  }
  function noiseBuffer(sec, brown) {
    const c = ac(), n = Math.floor(c.sampleRate * sec), b = c.createBuffer(1, n, c.sampleRate), d = b.getChannelData(0);
    let last = 0;
    for (let i = 0; i < n; i++) {
      const w = Math.random() * 2 - 1;
      if (brown) { last = (last + 0.02 * w) / 1.02; d[i] = last * 3.5; } else d[i] = w;
    }
    return b;
  }
  function src(buf, loop) { const s = ac().createBufferSource(); s.buffer = buf; s.loop = !!loop; return s; }
  function env(g, t, a, peak, hold, rel) {
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(peak, t + a);
    g.gain.setValueAtTime(peak, t + a + hold);
    g.gain.exponentialRampToValueAtTime(0.0001, t + a + hold + rel);
  }
  let white = null, brown = null;
  const W = () => (white = white || noiseBuffer(2, false)), B = () => (brown = brown || noiseBuffer(6, true));

  const S = {
    get enabled() { return enabled; },
    toggle() { enabled = !enabled; if (enabled) ac(); else { S.rain(false); S.hum(false); } document.body.classList.toggle("sound", enabled); return enabled; },
    static(dur = 0.6, level = 0.22) {
      if (!enabled || !ac()) return;
      const t = ctx.currentTime, s = src(W()), bp = ctx.createBiquadFilter(), g = ctx.createGain();
      bp.type = "bandpass"; bp.frequency.value = 2200; bp.Q.value = 0.7;
      s.connect(bp); bp.connect(g); g.connect(master);
      env(g, t, 0.02, level, dur, 0.25);
      s.start(t); s.stop(t + dur + 0.4);
    },
    squelch() {
      if (!enabled || !ac()) return;
      S.static(0.12, 0.16);
      const t = ctx.currentTime + 0.12, o = ctx.createOscillator(), g = ctx.createGain();
      o.type = "square"; o.frequency.setValueAtTime(1400, t); o.frequency.exponentialRampToValueAtTime(700, t + 0.06);
      o.connect(g); g.connect(master); env(g, t, 0.005, 0.03, 0.02, 0.05);
      o.start(t); o.stop(t + 0.12);
    },
    thunder(distance = 600) {
      if (!enabled || !ac()) return;
      const t = ctx.currentTime, s = src(B()), lp = ctx.createBiquadFilter(), g = ctx.createGain();
      const near = Math.max(0, Math.min(1, (900 - distance) / 500));   // the game: about -3.5 dB at 900 m
      lp.type = "lowpass"; lp.frequency.setValueAtTime(380 + 500 * near, t); lp.frequency.exponentialRampToValueAtTime(70, t + 4.5);
      s.connect(lp); lp.connect(g); g.connect(master);
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(0.35 + 0.45 * near, t + 0.12);
      g.gain.exponentialRampToValueAtTime(0.18 + 0.2 * near, t + 0.9);
      g.gain.exponentialRampToValueAtTime(0.0001, t + 5.2);
      s.start(t, Math.random() * 2); s.stop(t + 5.4);
    },
    rain(on) {
      if (on && enabled && ac() && !rainNode) {
        const s = src(W(), true), hp = ctx.createBiquadFilter(), lp = ctx.createBiquadFilter(), g = ctx.createGain();
        hp.type = "highpass"; hp.frequency.value = 900; lp.type = "lowpass"; lp.frequency.value = 6500;
        s.connect(hp); hp.connect(lp); lp.connect(g); g.connect(master);
        g.gain.setValueAtTime(0.0001, ctx.currentTime); g.gain.exponentialRampToValueAtTime(0.05, ctx.currentTime + 1.5);
        s.start(); rainNode = { s, g };
      } else if (!on && rainNode) {
        const { s, g } = rainNode; rainNode = null;
        g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 0.6); s.stop(ctx.currentTime + 0.7);
      }
    },
    clack() {
      if (!enabled || !ac()) return;
      const t = ctx.currentTime, s = src(W()), bp = ctx.createBiquadFilter(), g = ctx.createGain();
      bp.type = "bandpass"; bp.frequency.value = 900; bp.Q.value = 3;
      s.connect(bp); bp.connect(g); g.connect(master); env(g, t, 0.002, 0.5, 0.01, 0.09);
      s.start(t); s.stop(t + 0.2);
    },
    hum(on) {
      if (on && enabled && ac() && !humNode) {
        const o = ctx.createOscillator(), o2 = ctx.createOscillator(), lp = ctx.createBiquadFilter(), g = ctx.createGain();
        o.type = "sawtooth"; o.frequency.value = 50; o2.type = "square"; o2.frequency.value = 25;
        lp.type = "lowpass"; lp.frequency.value = 260;
        o.connect(lp); o2.connect(lp); lp.connect(g); g.connect(master);
        g.gain.setValueAtTime(0.0001, ctx.currentTime); g.gain.exponentialRampToValueAtTime(0.045, ctx.currentTime + 0.8);
        o.start(); o2.start(); humNode = { o, o2, g };
      } else if (!on && humNode) {
        const { o, o2, g } = humNode; humNode = null;
        g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 0.5); o.stop(ctx.currentTime + 0.6); o2.stop(ctx.currentTime + 0.6);
      }
    },
    crank(sec = 1.5) {
      if (!enabled || !ac()) return;
      const t = ctx.currentTime, o = ctx.createOscillator(), g = ctx.createGain(), lp = ctx.createBiquadFilter();
      o.type = "sawtooth"; o.frequency.setValueAtTime(14, t); o.frequency.linearRampToValueAtTime(42, t + sec);
      lp.type = "lowpass"; lp.frequency.value = 300;
      o.connect(lp); lp.connect(g); g.connect(master); env(g, t, 0.05, 0.08, sec - 0.1, 0.1);
      o.start(t); o.stop(t + sec + 0.2);
    },
    stopAll() { S.rain(false); S.hum(false); },
  };
  window.LLSfx = S;
})();
