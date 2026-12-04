"""Record real Chromium transition PNG frames with monotonic timing, encode and sample with ffmpeg.
Avoids native screencast resize artefacts. No deck mutation APIs or animation time manipulation.
"""
from pathlib import Path
import json,time,subprocess,tempfile
from PIL import Image,ImageDraw
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parents[1];Q=R/'qa/redesign-review'
ch=sorted((Path.home()/'Library/Caches/ms-playwright').glob('chromium-*/chrome-mac-arm64/*.app/Contents/MacOS/Google Chrome for Testing'))[-1]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=str(ch))
 for w,h in [(1920,1080),(1280,720)]:
  out=Q/'after'/f'{w}x{h}'/'motion';ctx=b.new_context(viewport={'width':w,'height':h},offline=True);pg=ctx.new_page();pg.goto((R/'presentation/index.html').as_uri());pg.evaluate('document.fonts.ready');pg.wait_for_timeout(400)
  state=lambda:pg.evaluate('window.__deck.state()');records=[]
  for guard in range(50):
   s=state()
   if s['cur']==12:break
   if s['step']==s['max']:
    pg.keyboard.press('ArrowRight');pg.wait_for_timeout(350);continue
   name=f's{s["cur"]+1:02d}-step{s["step"]+1:02d}';seq=out/(name+'-frames');seq.mkdir(exist_ok=True)
   frames=[]
   start=time.monotonic();p=seq/'f00.png';pg.screenshot(path=str(p));frames.append((time.monotonic()-start,p));pg.wait_for_timeout(180)
   key=time.monotonic()-start;pg.keyboard.press('ArrowRight')
   for i in range(1,13):
    p=seq/f'f{i:02d}.png';pg.screenshot(path=str(p));frames.append((time.monotonic()-start,p));pg.wait_for_timeout(35)
   # Still durations preserve the observed capture cadence; the PNGs themselves are unmodified.
   concat=seq/'frames.txt';lines=[]
   for i, (t,p) in enumerate(frames):
    duration=(frames[i+1][0]-t) if i+1<len(frames) else .18
    lines += ["file '"+p.name+"'",f'duration {duration:.6f}']
   lines += ["file '"+frames[-1][1].name+"'"]
   concat.write_text('\n'.join(lines)+'\n');clip=out/(name+'.mp4')
   subprocess.run(['ffmpeg','-v','error','-f','concat','-safe','0','-i',str(concat),'-vf','fps=25','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-y',str(clip)],check=True)
   sheet=Image.new('RGB',(1440,310),'#101820');draw=ImageDraw.Draw(sheet)
   for i,(t,label) in enumerate([(0,'begin'),(key-frames[0][0]+.14,'middle'),(frames[-1][0]-frames[0][0]-.02,'end')]):
    sample=seq/f'sample-{label}.png';subprocess.run(['ffmpeg','-v','error','-ss',str(t),'-i',str(clip),'-frames:v','1','-vf','scale=480:270','-y',str(sample)],check=True);sheet.paste(Image.open(sample),(i*480,35));draw.text((i*480+15,10),f'{name} | {label}',fill='white')
   sheet.save(out/(name+'.jpg'),quality=94)
   records.append({'name':name,'key_s':key,'frames':[{'time_s':round(t,5),'file':p.name} for t,p in frames],'clip':clip.name,'video_origin_capture_time_s':frames[0][0],'duration_s':frames[-1][0]-frames[0][0]+.18})
  (out/'CLEAN_RECORDING.json').write_text(json.dumps({'method':'unmodified Playwright PNG sequence, real ArrowRight, monotonic timing, ffmpeg concat video and extracted samples','records':records},indent=2)+'\n')
  sheets=[Image.open(p) for p in sorted(out.glob('s*-step*.jpg'))]
  for i in range(0,len(sheets),4):
   contact=Image.new('RGB',(1440,310*len(sheets[i:i+4])),'#101820')
   for j,im in enumerate(sheets[i:i+4]):contact.paste(im,(0,j*310))
   contact.save(out/f'contact-{i//4+1:02d}.jpg',quality=92)
  print(w,h,len(records),'clean transition clips',flush=True);ctx.close()
 b.close()
