"""Extract beginning/middle/end frames from real keyboard recording with ffmpeg, preserving source video."""
from pathlib import Path
import json,subprocess,tempfile
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parents[1];Q=R/'qa/redesign-review'
for phase in ['before','after']:
 for res in ['1920x1080','1280x720']:
  out=Q/phase/res;data=json.loads((out/'states.json').read_text());ts=[t for t in data['transitions'] if t['from'][0]==t['to'][0]]
  video=out/data['video'];frames=[]
  for t in ts:
   for delta in [-.08,.14,.46]:frames.append(max(0,round((t['time_s']+delta)*25)))
  ids=sorted(set(frames));select='+'.join('eq(n\\,%d)'%i for i in ids)
  motion=out/'motion';motion.mkdir(exist_ok=True)
  with tempfile.TemporaryDirectory(prefix='jury-motion-') as tmp:
   subprocess.run(['ffmpeg','-v','error','-i',str(video),'-vf',f'select={select},scale=480:270','-fps_mode','vfr',str(Path(tmp)/'f%04d.jpg')],check=True)
   lookup={n:Path(tmp)/f'f{i:04d}.jpg' for i,n in enumerate(ids,1)}
   sheets=[]
   for j,t in enumerate(ts):
    sheet=Image.new('RGB',(1440,310),'#101820');draw=ImageDraw.Draw(sheet)
    for k,(delta,label) in enumerate([(-.08,'begin'),(.14,'middle'),(.46,'end')]):
     frame=max(0,round((t['time_s']+delta)*25));p=lookup[frame];sheet.paste(Image.open(p),(k*480,34));draw.text((k*480+15,10),f's{t["to"][0]:02d} step{t["to"][1]:02d} | {label}',fill='white')
    dest=motion/f's{t["to"][0]:02d}-step{t["to"][1]:02d}.jpg';sheet.save(dest,quality=92);sheets.append(sheet)
   for n in range(0,len(sheets),4):
    contact=Image.new('RGB',(1440,310*len(sheets[n:n+4])),'#101820')
    for j,im in enumerate(sheets[n:n+4]):contact.paste(im,(0,j*310))
    contact.save(motion/f'contact-{n//4+1:02d}.jpg',quality=90)
  (motion/'TIMING.json').write_text(json.dumps({'source_video':data['video'],'sampling':'25 fps; time_s from keyboard capture clock; samples -0.08 / +0.14 / +0.46 seconds relative to key press; inspect as visual samples, not exhaustive frame certification','transitions':ts},indent=2)+'\n')
  print(phase,res,len(ts),'transition triptychs')
