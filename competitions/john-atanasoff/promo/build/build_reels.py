"""3 vertical Reels (1080x1920) from existing in-game reel clips. Captions = PIL PNG overlays (no drawtext in this ffmpeg)."""
import pathlib, subprocess, tempfile, shutil
from PIL import Image, ImageDraw, ImageFont
ROOT = pathlib.Path(__file__).resolve().parents[4]
REEL = ROOT/"renders/last_light/r7/reel"
OUT = ROOT/"competitions/john-atanasoff/promo/digital/reels"; OUT.mkdir(parents=True, exist_ok=True)
LOGO = ROOT/"projects/games/last_light/godot/assets/branding/logo_title.png"
F = pathlib.Path.home()/"Library/Fonts"
SERIF = str(F/"Literata-Medium.ttf"); SANS = str(F/"Inter-Bold.ttf"); SANSR = str(F/"Inter-Regular.ttf")
W, H = 1080, 1920
PARCH, AMBER, DIM, BG = (233,226,207), (255,179,71), (154,163,173), (10,15,23)
def wrap(d, text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur+" "+w).strip()
        if d.textlength(t, font=font) <= maxw: cur = t
        else: lines.append(cur); cur = w
    return lines + [cur]
def caption_png(text, path):
    im = Image.new("RGBA", (W, H), (0,0,0,0)); d = ImageDraw.Draw(im)
    for y in range(900, H):                                   # bottom scrim for legibility
        a = int(245 * ((y-900)/(H-900))**0.6); d.line([(0,y),(W,y)], fill=(10,15,23,a))
    for y in range(0, 300):                                   # top scrim behind the tag
        a = int(170 * (1-y/300)); d.line([(0,y),(W,y)], fill=(10,15,23,a))
    d.text((72, 120), "THE LAST LIGHT", font=ImageFont.truetype(SANS, 34), fill=AMBER+(255,))
    d.text((72, 168), "КАНАЛ 16 · 1971", font=ImageFont.truetype(SANSR, 26), fill=PARCH+(210,))
    font = ImageFont.truetype(SERIF, 66); lines = wrap(d, text, font, 880)
    y = 1500 - (len(lines)-1)*40
    d.rectangle([72, y+6, 78, y+len(lines)*86-14], fill=AMBER+(255,))
    for ln in lines:
        d.text((106, y), ln, font=font, fill=PARCH+(255,)); y += 86
    im.save(path)
def endcard_png(path):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    logo = Image.open(LOGO).convert("RGBA"); lw = 860; logo = logo.resize((lw, int(logo.height*lw/logo.width)))
    im.paste(logo, ((W-lw)//2, 700), logo)
    for i, (t, f, c) in enumerate([("Нощта на един фарови пазач", ImageFont.truetype(SERIF, 52), PARCH),
                                   ("Изтегли играта — линк в профила", ImageFont.truetype(SANS, 40), AMBER),
                                   ("dani-aisystems.github.io/the-last-light", ImageFont.truetype(SANSR, 32), DIM)]):
        w = d.textlength(t, font=f); d.text(((W-w)/2, 1060+i*90), t, font=f, fill=c)
    im.save(path)
REELS = {
 "reel1_fyrat": [("r03_ext_landing_bolt",0,5,"14 ноември 1971."),
                 ("r02_ext_top",2,7,"Над Хебридите бушува буря."),
                 ("r01_title_storm",6,11,"По радиото някой не вижда светлината ви.")],
 "reel2_kanal16": [("r04_dusk_window",0,5,"Канал 16."),
                   ("r05_dusk_desk",1,6,"Радио. Радар. Лампа."),
                   ("r13_door_ross",31,36,"Преди разсъмване някой ще се качи по стълбата.")],
 "reel3_svetlinata": [("r02_ext_top",5,10,"Поддържаш светлината да се върти."),
                      ("r11_log_1953",0,4,"Всичко се записва в дневника."),
                      ("r12_dawn_window",4,9,"Четири края. Една нощ.")],
}
ENC = ["-c:v","libx264","-preset","slow","-crf","18","-pix_fmt","yuv420p","-r","30","-c:a","aac","-b:a","160k","-ar","48000","-ac","2"]
def run(a): subprocess.run(["ffmpeg","-y","-loglevel","error"]+a, check=True)
tmp = pathlib.Path(tempfile.mkdtemp(prefix="reels_"))
try:
    endpng = tmp/"end.png"; endcard_png(endpng)
    for name, segs in REELS.items():
        parts = []
        for i,(clip,ss,to,cap) in enumerate(segs):
            cp = tmp/f"{name}_{i}.png"; caption_png(cap, cp); seg = tmp/f"{name}_{i}.mp4"
            fc = (f"[0:v]scale=-2:{H},crop={W}:{H}:(iw-{W})/2:0,setsar=1[v];[v][1:v]overlay=0:0:enable='between(t,0.5,{to-ss-0.3})',"
                  f"fade=t=in:st=0:d=0.4,fade=t=out:st={to-ss-0.4}:d=0.4[o];[0:a]afade=t=in:d=0.4,afade=t=out:st={to-ss-0.4}:d=0.4[a]")
            run(["-ss",str(ss),"-t",str(to-ss),"-i",str(REEL/f"{clip}.mp4"),"-i",str(cp),"-filter_complex",fc,"-map","[o]","-map","[a]"]+ENC+[str(seg)])
            parts.append(seg)
        end = tmp/f"{name}_end.mp4"
        run(["-loop","1","-t","3.5","-i",str(endpng),"-f","lavfi","-t","3.5","-i","anullsrc=r=48000:cl=stereo",
             "-vf","fade=t=in:st=0:d=0.5","-shortest"]+ENC+[str(end)]); parts.append(end)
        lst = tmp/f"{name}.txt"; lst.write_text("".join(f"file '{p}'\n" for p in parts))
        run(["-f","concat","-safe","0","-i",str(lst),"-c","copy","-movflags","+faststart",str(OUT/f"{name}.mp4")])
        print("built", name)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
