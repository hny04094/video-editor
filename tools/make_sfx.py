import numpy as np, wave
SR=44100; rng=np.random.default_rng(3)
def save(n,x):
    x=x/np.abs(x).max()*0.9; s=(np.stack([x,x],1)*32767).astype(np.int16)
    w=wave.open(f'sfx/{n}.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(s.tobytes())
t=lambda d: np.arange(int(SR*d))/SR
# type click
tt=t(0.06); n=rng.standard_normal(len(tt)); n=np.diff(np.concatenate([[0],n]))
save('type', n*np.exp(-tt*120)+0.6*np.sin(2*np.pi*1800*tt)*np.exp(-tt*200))
# whoosh
tt=t(0.55); n=rng.standard_normal(len(tt)); 
from numpy.fft import rfft,irfft
# band-sweep via simple moving filter
env=np.sin(np.pi*np.clip(tt/0.55,0,1))**2
out=np.zeros_like(n); y=0; 
fc=300+2500*np.sin(np.pi*tt/0.55)
a=np.exp(-2*np.pi*fc/SR)
for i in range(len(n)): y=a[i]*y+(1-a[i])*n[i]; out[i]=y
hp=np.diff(np.concatenate([[0],out]))
save('whoosh',(out*0.6+hp*3)*env)
# pop
tt=t(0.15); fr=900*np.exp(-tt*18)+250
save('pop',np.sin(2*np.pi*np.cumsum(fr)/SR)*np.exp(-tt*28))
# ding
tt=t(1.0); save('ding',(np.sin(2*np.pi*1318*tt)+0.5*np.sin(2*np.pi*2637*tt)*np.exp(-tt*5)+0.3*np.sin(2*np.pi*1975*tt))*np.exp(-tt*4.5)*np.minimum(tt/0.003,1))
# zoom (rising)
tt=t(0.4); fr=300+900*(tt/0.4)**2; n=rng.standard_normal(len(tt))*0.15
save('zoom',(np.sin(2*np.pi*np.cumsum(fr)/SR)*0.5+n)*np.sin(np.pi*tt/0.4))
# boing / bad (buzzer-ish soft)
tt=t(0.35); save('wrong',(np.sign(np.sin(2*np.pi*180*tt))*0.3+np.sin(2*np.pi*180*tt))*np.exp(-tt*6)*np.minimum(tt/0.01,1))
# thud
tt=t(0.5); fr=40+120*np.exp(-tt*25)
n=rng.standard_normal(len(tt))*np.exp(-tt*40)*0.5
save('thud',np.sin(2*np.pi*np.cumsum(fr)/SR)*np.exp(-tt*7)+n)
# shutter
tt=t(0.12); n=rng.standard_normal(len(tt)); n=np.diff(np.concatenate([[0],n]))
e=np.exp(-tt*80)+0.7*np.exp(-np.maximum(tt-0.05,0)*90)*(tt>0.05)
save('shutter',n*e)
