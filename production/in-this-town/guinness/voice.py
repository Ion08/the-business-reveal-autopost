from kokoro_onnx import Kokoro
from pathlib import Path
import numpy as np, soundfile as sf, json, os
model=Path(os.environ['KOKORO_MODEL_DIR'])
e=Kokoro(str(model/'kokoro-en.onnx'),str(model/'kokoro-voices.bin'))
sr=24000
R=np.random.default_rng(521)
lines=[
('am_fenrir','In this town,|a beer company|wants to settle|every argument.'),
('am_onyx','The golden plover.|Fastest bird in Europe.'),
('am_fenrir','Fastest game bird?|Prove it.'),
('am_michael','In nineteen fifty-one,|the boss of Guinness|got into that debate.|No book|could settle it.'),
('am_onyx','If nobody|has the answer,|why don’t we|make the book?'),
('am_michael','Guinness hired|two fact-finding twins.'),
('am_fenrir','Tallest person.|Fastest car.|Wait, is this|a beer ad?'),
('am_michael','It started out|as one.|A record book|to settle arguments|in pubs.'),
('am_michael','The first edition|came out in|nineteen fifty-five.'),
('am_onyx','People came for|the argument.'),
('am_fenrir','And Guinness|put its name|on the answer.')
]
audio=[]; scenes=[]; cues=[]; n=0
for i,(voice,parts) in enumerate(lines):
 parts=parts.split('|'); line=' '.join(parts)
 a,_=e.create(line,voice=voice,speed=1.14 if voice=='am_fenrir' else 1.12,lang='en-us')
 nz=np.flatnonzero(np.abs(a)>.012)
 a=np.asarray(a[max(0,nz[0]-360):nz[-1]+1000],dtype='float32')
 gap=round(sr*(.17 if i not in (3,7,9) else .24))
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
Path('src/timing.json').write_text(json.dumps({'scenes':scenes,'cues':cues,'frames':round(len(mix)/sr*30),'energy':[float(np.std(mix[i:i+800])) for i in range(0,len(mix),800)]}))
Path('story/script.txt').write_text('\n'.join(l.replace('|',' ') for _,l in lines)+'\n')
print(scenes,len(mix)/sr)
