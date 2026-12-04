"""Reels v2: raw film frame + black band with a typewritten caption (synth typewriter clicks). Run with tools/py."""
import pathlib, subprocess, sys, tempfile, shutil, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from artifacts import ROOT, PTMONO, F
REEL = ROOT/"renders/last_light/r7/reel"
OUT = ROOT/"competitions/john-atanasoff/promo/digital/reels"; OUT.mkdir(parents=True, exist_ok=True)
PAPER = (232, 224, 200); BLACK = (9, 8, 7)
W, VH, BH = 1080, 1500, 420
CPS = 17.0   # typed characters per second
def wrapl(text, font, maxw):
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if font.getlength(t) <= maxw: cur = t
        else: out.append(cur); cur = w
    return out + [cur]
def band_state(head, lines, n, cursor, size=(W, BH), f_cap=None, f_head=None, y0=96):
    im = Image.new("RGB", size, BLACK); d = ImageDraw.Draw(im)
    d.line([(70, 30), (W - 70, 30)], fill=(90, 84, 72), width=2)
    d.text((70, 52), head, font=f_head, fill=(150, 142, 124))
    left = n; y = y0; lh = 78; lastx = 70; lasty = y0
    for ln in lines:
        shown = ln[:max(0, left)]; left -= len(ln) + 1
        d.text((70, y), shown, font=f_cap, fill=PAPER)
        lastx, lasty = 70 + f_cap.getlength(shown), y
        if left < 0: break
        y += lh
    if cursor: d.rectangle([lastx + 3, lasty + 6, lastx + 23, lasty + 46], fill=PAPER)
    return im
def clicks(chars, t0, dur, path):
    sr = 48000; a = np.zeros(int(sr * dur), "float32"); rng = np.random.default_rng(4)
    for i, ch in enumerate(chars):
        t = t0 + i / CPS
        if ch == " ": amp, ln = 0.5, 0.020
        else: amp, ln = 0.9, 0.012
        s = int(t * sr); m = int(ln * sr)
        if s + m >= len(a): break
        env = np.exp(-np.linspace(0, 7, m)); nz = rng.normal(0, 1, m)
        nz = np.diff(np.concatenate([[0], nz]))           # crude high-pass = "tick"
        a[s:s + m] += (nz * env * amp * 0.45).astype("float32")
        if ch != " ":                                      # low thunk of the key bar
            a[s:s + m] += (np.sin(2 * np.pi * 140 * np.arange(m) / sr) * env * 0.25).astype("float32")
    a = np.clip(a, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((a * 32000).astype("int16").tobytes())
REELS = {
 "reel1_fyrat": [("r03_ext_landing_bolt",0,5,"14 ноември 1971.","NORTH POINT LIGHT · 16:20"),
                 ("r02_ext_top",2,7,"Над Хебридите бушува буря.","NORTH POINT LIGHT · ВАХТА"),
                 ("r01_title_storm",6,11,"По радиото някой не вижда светлината ви.","CH 16 · 2182 kc/s")],
 "reel2_kanal16": [("r04_dusk_window",0,5,"Канал 16.","CH 16 · 2182 kc/s"),
                   ("r05_dusk_desk",1,6,"Радио. Радар. Лампа.","NORTH POINT LIGHT · ВАХТА"),
                   ("r13_door_ross",31,36,"Преди разсъмване някой ще се качи по стълбата.","NORTH POINT LIGHT · 15.11.1971")],
 "reel3_svetlinata": [("r02_ext_top",5,10,"Поддържаш светлината да се върти.","NORTH POINT LIGHT · ВАХТА"),
                      ("r11_log_1953",0,4,"Всичко се записва в дневника.","STATION LOG"),
                      ("r12_dawn_window",4,9,"Четири края. Една нощ.","NORTH POINT LIGHT · 15.11.1971")],
}
END_LINES = ["THE LAST LIGHT", "", "Игра от първо лице.", "Изтегли я — линк в профила.", "", "dani-aisystems.github.io/", "the-last-light"]
ENC = ["-c:v","libx264","-preset","slow","-crf","18","-pix_fmt","yuv420p","-r","30","-c:a","aac","-b:a","160k","-ar","48000","-ac","2"]
def run(a): subprocess.run(["ffmpeg","-y","-loglevel","error"] + a, check=True)
f_cap = F(PTMONO, 56); f_head = F(PTMONO, 28, 1)
tmp = pathlib.Path(tempfile.mkdtemp(prefix="reels2_"))
def concat_list(states, path):
    with open(path, "w") as f:
        for p, d in states: f.write(f"file '{p}'\nduration {d:.4f}\n")
        f.write(f"file '{states[-1][0]}'\n")
def typed_states(prefix, make, nchars, seg_len, t0=0.5):
    states, k = [], 0
    states.append((_save(make(0, False), tmp / f"{prefix}_{k}.png"), t0)); k += 1
    for n in range(1, nchars + 1):
        states.append((_save(make(n, True), tmp / f"{prefix}_{k}.png"), 1 / CPS)); k += 1
    t = t0 + nchars / CPS; blink = True
    while t < seg_len:
        d = min(0.5, seg_len - t) + 0.001
        states.append((_save(make(nchars, blink), tmp / f"{prefix}_{k}.png"), d)); k += 1; t += d; blink = not blink
    return states
def _save(im, p): im.save(p); return p
try:
    for name, segs in REELS.items():
        parts = []
        for i, (clip, ss, to, cap, head) in enumerate(segs):
            seg_len = to - ss; lines = wrapl(cap, f_cap, W - 140); flat = " ".join(lines)
            states = typed_states(f"{name}_{i}", lambda n, c: band_state(head, lines, n, c, f_cap=f_cap, f_head=f_head), len(flat), seg_len)
            lst = tmp / f"{name}_{i}.txt"; concat_list(states, lst)
            cw = tmp / f"{name}_{i}.wav"; clicks(flat, 0.5, seg_len, cw); seg = tmp / f"{name}_{i}.mp4"
            fc = (f"[0:v]scale=-2:{VH},crop={W}:{VH}:(iw-{W})/2:0,eq=saturation=0.82,noise=alls=7:allf=t,setsar=1[v];"
                  f"[1:v]fps=30,format=yuv420p,setsar=1[b];[v][b]vstack=inputs=2[o];"
                  f"[0:a]afade=t=in:d=0.04,afade=t=out:st={seg_len-0.08:.2f}:d=0.08[a0];[2:a]volume=0.55[a1];[a0][a1]amix=inputs=2:duration=first:normalize=0[a]")
            run(["-ss",str(ss),"-t",str(seg_len),"-i",str(REEL/f"{clip}.mp4"),"-f","concat","-safe","0","-i",str(lst),"-i",str(cw),
                 "-filter_complex",fc,"-map","[o]","-map","[a]","-t",str(seg_len)] + ENC + [str(seg)])
            parts.append(seg)
        # end card: whole frame typed
        f_big = F(PTMONO, 96, 1); f_mid = F(PTMONO, 52); f_small = F(PTMONO, 38)
        fonts = [f_big, f_mid, f_mid, f_mid, f_mid, f_small, f_small]
        def end_state(n, cur):
            im = Image.new("RGB", (W, 1920), BLACK); d = ImageDraw.Draw(im); y = 640; left = n; lx = ly = 0
            for ln, ft in zip(END_LINES, fonts):
                shown = ln[:max(0, left)]; left -= len(ln)
                d.text((70, y), shown, font=ft, fill=PAPER if ft is not f_small else (150, 142, 124))
                lx, ly = 70 + ft.getlength(shown), y
                if left <= 0 and ln: break
                y += int(ft.size * 1.5)
            if cur: d.rectangle([lx + 3, ly + 4, lx + 3 + ft.size * 0.5, ly + ft.size], fill=PAPER)
            return im
        total = sum(len(l) for l in END_LINES); seg_len = 0.5 + total / CPS + 1.8
        states = typed_states(f"{name}_end", end_state, total, seg_len)
        lst = tmp / f"{name}_end.txt"; concat_list(states, lst); cw = tmp / f"{name}_end.wav"
        clicks("".join(END_LINES), 0.5, seg_len, cw); end = tmp / f"{name}_end.mp4"
        run(["-f","concat","-safe","0","-i",str(lst),"-i",str(cw),"-filter_complex","[0:v]fps=30,format=yuv420p,setsar=1[o];[1:a]volume=0.55[a]",
             "-map","[o]","-map","[a]","-t",f"{seg_len:.2f}"] + ENC + [str(end)]); parts.append(end)
        lst = tmp / f"{name}_all.txt"; lst.write_text("".join(f"file '{p}'\n" for p in parts))
        run(["-f","concat","-safe","0","-i",str(lst),"-c","copy","-movflags","+faststart",str(OUT/f"{name}.mp4")]); print("built", name)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
