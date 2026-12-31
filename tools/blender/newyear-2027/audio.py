import numpy as np,wave
SR=44100; FPS=24; N=int(SR*16); L=np.zeros(N+SR*4); R=L.copy(); rng=np.random.default_rng(3)
def add(t,x,g=1,pan=0):
    i=int(t*SR); n=min(len(x),len(L)-i); L[i:i+n]+=x[:n]*g*(1-pan)**.5; R[i:i+n]+=x[:n]*g*(1+pan)**.5
T=lambda d:np.arange(int(SR*d))/SR
hz=lambda m:440*2**((m-69)/12)
def box(m,d=1.6):  # music box / glockenspiel
    t=T(d);f=hz(m); return (np.sin(2*np.pi*f*t)*np.exp(-3.2*t)+.35*np.sin(2*np.pi*f*3.01*t)*np.exp(-7*t)+.16*np.sin(2*np.pi*f*5.4*t)*np.exp(-14*t))*np.minimum(1,t/.002)
def pad(m,d,a=.5):
    t=T(d);f=hz(m); e=np.minimum(1,t/a)*np.minimum(1,(d-t)/.6); return sum(np.sin(2*np.pi*f*k*(1+c)*t+k)/k**2 for k in(1,2,3) for c in(-.002,.002))*e*.3
def hop(m): t=T(.16); return np.sin(2*np.pi*np.cumsum(hz(m)*(1+.9*t/.16))/SR)*np.sin(np.pi*t/.16)**2
def noise(d,lo,hi):
    n=int(SR*d); s=np.fft.rfft(rng.normal(size=n)); f=np.fft.rfftfreq(n,1/SR); s[(f<lo)|(f>hi)]=0; x=np.fft.irfft(s,n); return x/np.abs(x).max()
f=lambda n:(n-1)/FPS
# night: soft pad, wind
for m in(48,55,60,64): add(0,pad(m,5.6,1.2),.10)
w=noise(5.6,150,700); add(0,w*np.sin(np.pi*np.linspace(0,1,len(w)))**.7,.05)
# every landing plays its digit
def runs(start,d,n,oct_,g):
    for i in range(n):
        add(f(start+i*d),hop(67+12*oct_),.05)
        if i<4: add(f(start+(i+1)*d),box([72,76,79,84][i]+12*oct_-12),g,(i-1.5)*.35)
runs(3,12,5,1,.30); runs(27,12,5,1,.30); runs(60,14,4,0,.42)
for i in range(4): # heavy sheep thump
    t=T(.3); add(f(60+(i+1)*14),np.sin(2*np.pi*(70*t+25*np.exp(-20*t)/-20))*np.exp(-13*t),.4)
# squash: creaking slide down, then silence, then boing
t=T(.5); add(f(116),np.sin(2*np.pi*np.cumsum(330*2**(-1.4*t/.5)*(1+.03*np.sin(2*np.pi*17*t)))/SR)*(1-t/.5)*np.minimum(1,t/.02),.16)
t=T(.9); add(f(130),np.sin(2*np.pi*np.cumsum(190*2**(2*np.minimum(t/.25,1))*(1+.16*np.sin(2*np.pi*13*t)*np.exp(-4*t)))/SR)*np.exp(-4.5*t),.26)
t=T(1.6); add(f(132),np.sin(2*np.pi*(52*t+3*(1-np.exp(-18*t))))*np.exp(-3.5*t),.55)
s=noise(1.8,2500,12000); add(f(132),s*np.exp(-3.2*T(1.8)),.16)
for k in range(26): add(f(134)+k*.055+rng.uniform(0,.03),box(rng.choice([84,86,88,91,93,96,98,100]),.9),.055,rng.uniform(-.8,.8))
# sheep C lands on the 7, A & B return
for fr,m in((174,60),(216,64),(232,67)): add(f(fr),box(m+12),.28); t=T(.25); add(f(fr),np.sin(2*np.pi*62*t)*np.exp(-14*t),.3)
# the horse: hoof clops at the start, take-off and landing
def clop(fq): t=T(.09); return (np.sin(2*np.pi*fq*t)+.5*np.sin(2*np.pi*fq*2.7*t))*np.exp(-60*t)
for fr in(2,8,20,26,153,156): add(f(fr),clop(620 if fr%4 else 520),.2,-.6)
add(f(160),hop(55),.10)
for k in range(4): add(f(186)+k*.045,clop([520,640,560,700][k]),.26)
# little bounces while everyone holds the final pose
for fr in(266,280,294,316,330,344,366): add(f(fr),hop(79),.018,-.4)
for fr in(273,287,301,318,345,359): add(f(fr),hop(76),.018,.1)
for fr in(280,296,323,337,351): add(f(fr),hop(72),.022,.5)
# Auld Lang Syne (traditional), first two phrases, from f150 to the end; quarter=.42s
q=.345; t0=f(150)
mel=[(60,1),(65,1.5),(65,.5),(65,1),(69,1),(67,1.5),(65,.5),(67,1),(69,1),(65,1.5),(65,.5),(69,1),(72,1),(74,3)]
b=0
for m,d in mel: add(t0+b*q,box(m+12,2),.36,-.1); add(t0+b*q,box(m,1.6),.14,.1); b+=d
end=[(74,1),(72,1.5),(69,.5),(69,1),(65,1),(67,1.5),(65,.5),(67,1),(69,.5),(67,.5),(65,3)]
t1=t0+b*q
for m,d in end: 
    tt=t0+b*q; add(tt,box(m+12,2.2),.36,-.1); add(tt,box(m,1.6),.14,.1); b+=d
print('melody ends',t0+b*q)
bar=[(53,60,65,69),(55,60,64,70),(53,60,65,69),(58,62,65,70),(53,60,65,69),(55,60,64,70)]
for i,c in enumerate(bar):
    s0=t0+(1+4*i)*q; 
    for m in c: add(s0,pad(m,4*q+.5,.15),.085)
    for k in range(4): add(s0+k*q,box(c[k]+(0),1),.10,.3)
for m in(41,53,60,65,69): add(t0+25*q,pad(m,3.2,.1),.09)
# title letters pop
for i in range(4): add(f(256+i*5),box([77,81,84,89][i],1.2),.2)
# small stereo reverb
def rev(x,seed):
    r=np.random.default_rng(seed); n=int(SR*1.7); ir=r.normal(size=n)*np.exp(-4*np.arange(n)/SR); ir[:400]=0; ir/=np.sqrt((ir**2).sum()); M=len(x)+n
    return np.fft.irfft(np.fft.rfft(x,M)*np.fft.rfft(ir,M),M)[:len(x)]
L,R=L+.2*rev(L,1),R+.2*rev(R,2); x=np.stack([L,R],1)[:N]; k=int(SR*.9); x[-k:]*=np.linspace(1,0,k)[:,None]**1.5
x=np.tanh(x/np.percentile(np.abs(x),99.9)*.8); x*=.89/np.abs(x).max(); print('rms',np.sqrt((x**2).mean()))
w=wave.open('music.wav','wb'); w.setparams((2,2,SR,0,'NONE','')); w.writeframes((x*32767).astype('<i2').tobytes())
