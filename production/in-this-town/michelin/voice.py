from kokoro_onnx import Kokoro
from pathlib import Path
import numpy as np, soundfile as sf, json, os
model=Path(os.environ['KOKORO_MODEL_DIR'])
e=Kokoro(str(model/'kokoro-en.onnx'),str(model/'kokoro-voices.bin'))
sr=24000
R=np.random.default_rng(521)
lines=[
('am_fenrir','In this town,|the tire shop|gives away|dinner recommendations.'),
('am_fenrir','I only wanted|a new tire.'),
('am_onyx','Here.|Take the guide.|It’s free.'),
('am_fenrir','First, I drove|to the next village|for dinner.'),
('am_fenrir','Then I drove|twice as far|for dessert.'),
('am_fenrir','Then my tires|wore out.'),
('am_onyx','Back so soon?'),
('am_fenrir','That was|Michelin’s idea.|In nineteen hundred,|they handed out|free road guides.'),
('am_fenrir','The more|you drove,|the more tires|you’d need.'),
('am_fenrir','The guide|eventually started|awarding stars|to restaurants.'),
('am_fenrir','The dinner|was never|the product.'),
('am_fenrir','It was|the reason|to drive.')
]
audio=[]; scenes=[]; cues=[]; n=0
for i,(voice,parts) in enumerate(lines):
 parts=parts.split('|'); line=' '.join(parts)
 a,_=e.create(line,voice=voice,speed=1.09 if voice=='am_fenrir' else 1.14,lang='en-us')
 nz=np.flatnonzero(np.abs(a)>.012)
 a=np.asarray(a[max(0,nz[0]-360):nz[-1]+1000],dtype='float32')
 gap=round(sr*(.26 if i not in (5,10) else .41))
 dur=len(a)/sr; start=n/sr
 w=np.array([len(p)+5 for p in parts],float); cuts=np.r_[0,np.cumsum(w)/w.sum()*dur]
 if len(parts)==1: cuts=np.array([0,dur])
 for j,part in enumerate(parts): cues.append([round((start+cuts[j])*30),round((start+cuts[j+1])*30),part])
 scenes.append([round(start*30),round((start+dur)*30)])
 audio.extend((a,np.zeros(gap,dtype='float32'))); n+=len(a)+gap
audio.append(np.zeros(sr//3,dtype='float32'))
mix=np.concatenate(audio)
t=np.arange(len(mix))/sr
bed=np.zeros_like(mix)
for j,st in enumerate(np.arange(0,t[-1],.30)):
 pos=round(st*sr); ln=min(round(.27*sr),len(bed)-pos); z=np.arange(ln)/sr; hz=[130.8,164.8,196,261.6,146.8,174.6,220,293.6][j%8]
 bed[pos:pos+ln]+=(np.sin(2*np.pi*z*hz)+.24*np.sin(2*np.pi*z*hz*2))*np.exp(-z*16)*np.minimum(z*180,1)*.036
for i,(a,b) in enumerate(scenes):
 pos=round(a/30*sr); ln=min(sr//4,len(bed)-pos); z=np.arange(ln)/sr
 f=([230,127,540,220,320,120,430,275,260,730,145,490][i])
 s=np.sin(2*np.pi*(f*z-72*z*z))+R.normal(0,.25,ln)
 bed[pos:pos+ln]+=s*np.minimum(z*620,1)*np.exp(-z*18)*.085
mix=mix*.95+bed
sf.write('mix.wav',np.clip(mix,-.98,.98),sr)
Path('src/timing.json').write_text(json.dumps({'scenes':scenes,'cues':cues,'frames':round(len(mix)/sr*30)}))
Path('story/script.txt').write_text('\n'.join(l.replace('|',' ') for _,l in lines)+'\n')
print(scenes,len(mix)/sr)
