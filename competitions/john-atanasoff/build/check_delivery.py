"""Open the extracted offline package and the actual PDF separately in Chromium; verify the manifest."""
from pathlib import Path
import hashlib,json,zipfile,time
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parents[1];Q=R/'qa/redesign-review'
ver=json.loads((R/'presentation/VERSION.json').read_text())['deck_version']
out=Q/'extracted-jury'/ver;out.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(R/'The_Last_Light_zashtita_offline.zip') as z:z.extractall(out)
m=json.loads((out/'MANIFEST.json').read_text())
for path,sha in m['sha256'].items():assert hashlib.sha256((out/path).read_bytes()).hexdigest()==sha,path
rep={'deck_version':ver,'manifest_files_verified':len(m['sha256']),'console_errors':[],'network_requests':[],'offline':True}
ch=sorted((Path.home()/'Library/Caches/ms-playwright').glob('chromium-*/chrome-mac-arm64/*.app/Contents/MacOS/Google Chrome for Testing'))[-1]
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=False,executable_path=str(ch))
 ctx=b.new_context(viewport={'width':1280,'height':720},offline=True)
 pg=ctx.new_page();pg.on('console',lambda m:rep['console_errors'].append(m.text) if m.type=='error' else None);pg.on('pageerror',lambda e:rep['console_errors'].append(str(e)));pg.on('request',lambda r:rep['network_requests'].append(r.url) if r.url.startswith(('https:','http:')) else None)
 pg.goto((out/'index.html').as_uri());pg.evaluate('document.fonts.ready');pg.wait_for_timeout(400)
 st=lambda:pg.evaluate('window.__deck.state()');seq=[]
 for _ in range(100):
  s=st();key=[s['cur'],s['step']]
  if seq and key==seq[-1]:break
  seq.append(key);pg.keyboard.press('ArrowRight');pg.wait_for_timeout(60)
 assert len(seq)==21;assert len({x[0] for x in seq})==13
 for expected in reversed(seq[:-1]):
  pg.keyboard.press('ArrowLeft');pg.wait_for_timeout(40);s=st();assert [s['cur'],s['step']]==expected
 rep['forward_states']=len(seq);rep['backward_states']=len(seq)-1
 rep['broken_images']=pg.evaluate("Array.from(document.images).filter(i=>!i.complete||!i.naturalWidth).map(i=>i.src)")
 assert not rep['broken_images']
 pg.keyboard.press('End');pg.wait_for_timeout(400);pg.screenshot(path=str(Q/'offline-extracted-s13.png'))
 # Open PDF in a separate real viewer tab; HTML is not used to produce this screenshot.
 pdfpg=ctx.new_page();pdfpg.goto((out/'The_Last_Light_zashtita.pdf').as_uri());pdfpg.wait_for_timeout(1500);pdfpg.screenshot(path=str(Q/'pdf-native-viewer.png'))
 rep['pdf_viewer_url']=pdfpg.url;rep['pdf_embeds']=pdfpg.locator('embed[type="application/pdf"]').count();pdfpg.close();ctx.close()
 b.close()
 b=pw.chromium.launch(executable_path=str(ch))
 rep['recorded_trailer_browser']='fresh headless Chromium; PDF was opened in headed Chromium'
 # Dedicated 22-second real keyboard playback, recorded, from the extracted package.
 vc=b.new_context(viewport={'width':1280,'height':720},offline=True,record_video_dir=str(Q/'trailer-video'),record_video_size={'width':1280,'height':720})
 vp=vc.new_page();t0=time.monotonic();vp.goto((out/'index.html').as_uri()+'#3');vp.bring_to_front();vp.evaluate('document.fonts.ready');vp.wait_for_timeout(500)
 vp.on('pageerror',lambda e:rep['console_errors'].append(str(e)))
 vp.on('request',lambda r:rep['network_requests'].append(r.url) if r.url.startswith(('https:','http:')) else None)
 tplay=time.monotonic()-t0;vp.keyboard.press('ArrowRight');vp.wait_for_timeout(400);vp.screenshot(path=str(Q/'trailer-start.png'));vp.wait_for_timeout(10600);vp.screenshot(path=str(Q/'trailer-middle.png'))
 rep['video_mid']=vp.evaluate("(()=>{let v=document.querySelector('video');return {state:window.__deck.state(),time:v.currentTime,paused:v.paused,visibility:document.visibilityState,error:v.error?.message}})()")
 (Q/'DELIVERY_PROGRESS.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2)+'\n')
 vp.wait_for_function("document.querySelector('video').ended",timeout=40000);vp.screenshot(path=str(Q/'trailer-end.png'))
 rep['video']=vp.evaluate("(()=>{const v=document.querySelector('video');return {duration:v.duration,currentTime:v.currentTime,ended:v.ended,muted:v.muted,decodedAudioBytes:v.webkitAudioDecodedByteCount}})()")
 rep['video']['play_key_time_s']=tplay;vid=vp.video;vc.close();rep['video']['recording']=str(Path(vid.path()).relative_to(Q));b.close()
assert rep['video']['ended'] and rep['video']['decodedAudioBytes']>0 and not rep['video']['muted']
assert not rep['console_errors'] and not rep['network_requests']
(Q/'DELIVERY_CHECK.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(rep,ensure_ascii=False,indent=1))
