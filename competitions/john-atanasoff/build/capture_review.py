#!/usr/bin/env python3
"""Capture the real keyboard-driven deck, every stable state, with transition video and DOM evidence."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("--phase", required=True, choices=("before", "after"))
ap.add_argument("--deck", type=Path, default=ROOT / "presentation")
ap.add_argument("--out", type=Path, default=ROOT / "qa/redesign-review")
ap.add_argument("--headed", action="store_true")
args = ap.parse_args()

GEOMETRY = r"""() => {
 const stage = document.getElementById('stage').getBoundingClientRect();
 const slide = document.querySelector('.slide.on');
 const visible = e => {
   for (let p=e; p && p!==slide.parentElement; p=p.parentElement) {
     let s=getComputedStyle(p);
     if(s.display==='none'||s.visibility==='hidden'||Number(s.opacity)<0.99) return false;
   } return true;
 };
 const text=[]; let nodeId=0; const walker=document.createTreeWalker(slide,NodeFilter.SHOW_TEXT);
 while(walker.nextNode()) {
  const n=walker.currentNode, e=n.parentElement;
  if(!n.textContent.trim()||!visible(e)) continue;
  nodeId++;
  const r=document.createRange();r.selectNodeContents(n);
  const fs=parseFloat(getComputedStyle(e).fontSize);
  for(const b of r.getClientRects()) if(b.width&&b.height) text.push({text:n.textContent.trim().slice(0,100),
   nodeId,x:b.x-stage.x,y:b.y-stage.y,w:b.width,h:b.height,fontDesign:fs,fontScreen:fs*stage.width/1920});
 }
 const outside=text.filter(b=>b.x < -1||b.y < -1||b.x+b.w>stage.width+1||b.y+b.h>stage.height+1);
 const overlaps=[];
 for(let i=0;i<text.length;i++)for(let j=i+1;j<text.length;j++){
  const a=text[i],b=text[j],ox=Math.min(a.x+a.w,b.x+b.w)-Math.max(a.x,b.x),oy=Math.min(a.y+a.h,b.y+b.h)-Math.max(a.y,b.y);
  if(a.nodeId===b.nodeId) continue;
  if(ox>3 && oy>3)overlaps.push([a.text,b.text,Math.round(ox),Math.round(oy)]);
 }
 return {outside,overlaps,text,minFontScreen:Math.min(...text.map(b=>b.fontScreen)),
   images:Array.from(slide.images||slide.querySelectorAll('img')).filter(visible).map(e=>({src:e.getAttribute('src'),loaded:e.complete&&e.naturalWidth>0})),
   visibleText:slide.innerText};
}"""

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

browser_candidates = sorted((Path.home() / "Library/Caches/ms-playwright").glob(
    "chromium-*/chrome-mac-arm64/*.app/Contents/MacOS/Google Chrome for Testing"))
executable = os.environ.get("CHROMIUM_PATH") or (str(browser_candidates[-1]) if browser_candidates else None)
args.out.mkdir(parents=True, exist_ok=True)
source_files = [p for p in args.deck.rglob("*") if p.is_file() and not any(x.startswith('.') for x in p.relative_to(args.deck).parts)]
summary = {"phase":args.phase,"browser_mode":"headed" if args.headed else "headless","deck":str(args.deck.relative_to(ROOT)) if args.deck.is_relative_to(ROOT) else str(args.deck),
           "navigation":"Home then repeated ArrowRight; ArrowLeft reverses every observed state", "resolutions":[],
           "source_sha256":{str(p.relative_to(args.deck)):sha(p) for p in source_files}}
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=not args.headed, **({"executable_path":executable} if executable else {}))
    for w,h in [(1920,1080),(1280,720)]:
        out = args.out / args.phase / f"{w}x{h}"
        out.mkdir(parents=True, exist_ok=True)
        ctx = browser.new_context(viewport={"width":w,"height":h},offline=True,
              record_video_dir=str(out / "video"),record_video_size={"width":w,"height":h})
        page = ctx.new_page()
        started = time.monotonic()
        result={"viewport":[w,h],"states":[],"transitions":[],"errors":[],"network_requests":[]}
        page.on("pageerror", lambda e:result["errors"].append(str(e)))
        page.on("console", lambda m:result["errors"].append(m.text) if m.type=="error" else None)
        page.on("request", lambda r:result["network_requests"].append(r.url) if r.url.startswith(("http:","https:")) else None)
        page.goto((args.deck.resolve()/"index.html").as_uri())
        page.evaluate("document.fonts.ready")
        page.keyboard.press("Home")
        page.wait_for_timeout(500)
        state=lambda:page.evaluate("window.__deck.state()")
        observed=[]
        for guard in range(160):
            s=state(); key=(s["cur"],s["step"])
            if observed and key==observed[-1]:break
            observed.append(key)
            name=f"s{s['cur']+1:02d}-step{s['step']:02d}.png"
            page.screenshot(path=str(out/name))
            geo=page.evaluate(GEOMETRY)
            result["states"].append({"slide":s["cur"]+1,"step":s["step"],"file":name,"geometry":geo})
            t=time.monotonic()-started
            page.keyboard.press("ArrowRight")
            page.wait_for_timeout(500)
            new=state()
            if (new['cur'],new['step']) != key:
                result["transitions"].append({"from":[key[0]+1,key[1]],"to":[new['cur']+1,new['step']],"time_s":round(t,3)})
        else:raise RuntimeError("Navigation did not reach a stable last slide")
        assert len({s[0] for s in observed})==13,observed
        result['backward_matches']=True
        for expected in reversed(observed[:-1]):
            page.keyboard.press('ArrowLeft');page.wait_for_timeout(70)
            s=state()
            if (s['cur'],s['step'])!=expected:result['backward_matches']=False
        assert result['backward_matches']
        result['fonts']=page.evaluate("Array.from(document.fonts).filter(f=>f.status==='loaded').map(f=>f.family+' '+f.weight)")
        video = page.video
        ctx.close()
        result['video']=str(Path(video.path()).relative_to(out))
        (out/'states.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        summary['resolutions'].append({"viewport":[w,h],"states":len(observed),"slides":13,
           "outside":sum(len(s['geometry']['outside']) for s in result['states']),
           "overlaps":sum(len(s['geometry']['overlaps']) for s in result['states']),
           "errors":result['errors'],"network_requests":result['network_requests'],"backward_matches":result['backward_matches']})
        print(summary['resolutions'][-1],flush=True)
    browser.close()
(args.out / args.phase / 'capture-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
