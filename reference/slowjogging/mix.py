import numpy as np, wave, subprocess, sys
SR=44100; END=float(sys.argv[1])
def rd(p):
    w=wave.open(p); a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768
    return a.reshape(-1,w.getnchannels())
subprocess.run(["ffmpeg","-v","error","-y","-i","dl/v.mp4","-t",str(END),"-ac","2","-ar","44100","voice.wav"],check=True)
v=rd('voice.wav'); N=len(v)
BGM=sys.argv[2] if len(sys.argv)>2 else 'bgm3.wav'; OUTW=sys.argv[3] if len(sys.argv)>3 else 'mix.wav'
b=rd(BGM); b0=b.copy()
XF=int(2.0*SR)
while len(b)<N:
    r=np.linspace(0,1,XF)[:,None]
    b=np.concatenate([b[:-XF], b[-XF:]*(1-r)+b0[:XF]*r, b0[XF:]])
b=b[:N]
if len(b)<N: b=np.pad(b,((0,N-len(b)),(0,0)))
# voice envelope
hop=441; m=np.sqrt(np.convolve((v[:,0]**2), np.ones(hop*4)/(hop*4), 'same'))
th=0.02; act=(m>th).astype(np.float32)
# smooth: attack 50ms release 400ms
g=np.zeros(N,np.float32); y=0
a_at=1-np.exp(-1/(0.05*SR)); a_rl=1-np.exp(-1/(0.4*SR))
for i in range(0,N,hop):
    tgt=act[i]; c=a_at if tgt>y else a_rl
    y+= (tgt-y)*(1-(1-c)**hop); g[i:i+hop]=y
vr=np.sqrt(np.mean(v**2)); print('voice rms',vr, 'peak',abs(v).max())
bg=(0.27-0.15*g)*0.65  # duck (music lowered ~3.7dB)
bgm=b*bg[:,None]*(vr/np.sqrt(np.mean(b**2))) *0.9
# sfx
S={k:rd(f'sfx/{k}.wav') for k in ['type','whoosh','pop','ding','zoom','wrong','thud','shutter']}
G={'type':0.35,'whoosh':0.35,'pop':0.35,'ding':0.25,'zoom':0.3,'wrong':0.3,'thud':0.6,'shutter':0.4}
ev=[]
for t0,title in [(68.85,"슬로우조깅 자세"),(200.59,"슬로우조깅, 처음 시작한다면?"),(237.03,"런닝머신 슬로우조깅만의 효과는?")]:
  for i,ch in enumerate(title):
    if ch!=' ': ev.append((t0+i*0.11,'type'))
# RULE v4: buzzer ('wrong') removed entirely; topic graphic at 56.7 removed with its sound
ev+=[(19.85,'whoosh'),(87.0,'whoosh'),(97.4,'shutter'),(130.4,'whoosh'),(412.45,'pop')]
print('sfx events',len(ev))
sf=np.zeros_like(v)
for t,k in ev:
    i=int(t*SR); x=S[k]*G[k]*vr/0.1; n=min(len(x),N-i)
    if n>0: sf[i:i+n]+=x[:n]
mix=v+bgm+sf
# fades
fi=int(0.4*SR); fo=int(0.6*SR)
mix[:fi]*=np.linspace(0,1,fi)[:,None]; mix[-fo:]*=np.linspace(1,0,fo)[:,None]
mix/=max(1,abs(mix).max()/0.95)
w=wave.open(OUTW,'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype(np.int16).tobytes())
print('ok')
