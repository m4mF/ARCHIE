# Synthesises eleven seconds of rain for the test recording: no foreign sound, so nothing to license.
import numpy as np, wave, sys
from scipy.signal import butter, sosfilt
r=24000; n=int(11*r); g=np.random.default_rng(2077); t=np.arange(n)/r
def band(x,lo,hi): return sosfilt(butter(2,[lo,hi],'band',fs=r,output='sos'),x)
w=g.standard_normal(n); bed=band(w,500,7000)*.5+band(g.standard_normal(n),120,500)*.35
bed*=1+.18*np.interp(t,np.linspace(0,11,24),g.standard_normal(24)); bed/=bed.std()
drops=np.zeros(n)
for _ in range(11*85):  # single drops nearby, some on the skin
    at=int(g.integers(0,n-1200)); near=g.random()<.12; f=g.uniform(500,1100) if near else g.uniform(1800,6000)
    k=np.arange(1100); env=np.exp(-k/(r*(.006 if near else .0022)))
    drops[at:at+1100]+=np.sin(2*np.pi*f*k/r*(1-.12*k/1100))*env*g.lognormal(0,.6)*(1.3 if near else .6)
x=bed*.055+drops*.055
x*=np.clip(t/1.4,0,1)**1.5; tail=int(.02*r); x[-tail:]*=np.linspace(1,0,tail)
x=np.tanh(x*1.2)*.8; print('peak',abs(x).max(),'rms',x[r*2:].std())
with wave.open(sys.argv[1],'wb') as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(r); f.writeframes((x*32767).astype('<i2').tobytes())
