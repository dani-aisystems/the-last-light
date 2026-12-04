#!/usr/bin/env python3
"""Contact strips preserve a common scale across every click, before and after."""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--phase',required=True,choices=['before','after'])
a=ap.parse_args();base=ROOT/'qa/redesign-review'/a.phase
font=ImageFont.truetype(str(ROOT/'presentation/assets/fonts/Inter-Regular.ttf'),18)
for size in ['1920x1080','1280x720']:
    folder=base/size
    report=json.loads((folder/'states.json').read_text())
    dest=folder/'strips';dest.mkdir(exist_ok=True)
    overview=Image.new('RGB',(1920,1800),'#10151c')
    for number in range(1,14):
        states=[s for s in report['states'] if s['slide']==number]
        strip=Image.new('RGB',(480*len(states),306),'#10151c');draw=ImageDraw.Draw(strip)
        for i,s in enumerate(states):
            im=Image.open(folder/s['file']).convert('RGB').resize((480,270),Image.Resampling.LANCZOS)
            strip.paste(im,(i*480,0));draw.text((i*480+12,280),f"{number:02d} / клик {s['step']:02d}",font=font,fill='#f4ecda')
        strip.save(dest/f's{number:02d}.jpg',quality=92)
        final=Image.open(folder/states[-1]['file']).convert('RGB').resize((640,360),Image.Resampling.LANCZOS)
        overview.paste(final,(((number-1)%3)*640,((number-1)//3)*360))
    overview.save(folder/'overview.jpg',quality=92)
    print(a.phase,size,'13 strips + overview')
