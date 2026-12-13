import re,statistics as st,datetime as dt,sys
sys.path.insert(0,'hub')
from tts import sentences
rows=[]
for line in open('/home/WangoNYU/.local/state/sidetone/voice.log',errors='replace'):
    line=line.replace('\0','')
    m=re.search(r'^(\S+ \S+) \[(\w+)\] src=(\S+) (\S+) voice=(\S+) waited=(-?\d+)ms first_audio=(\d+)ms(?: heard=(\d+)ms)? speech=(.*)',line)
    if m:
        t,s,src,out,v,w,fa,h,sp=m.groups()
        rows.append((dt.datetime.fromisoformat(t),s,src,out,v,int(w),int(fa),int(h) if h else None,sp))
rows=[r for r in rows if r[0]>=dt.datetime(2026,11,29) and not r[4].startswith(('zh:','piper:','clone:','sample:','rec:'))]
prev=None
data=[]
for r in rows:
    first=sentences(r[8])[0]; words=len(first.split())
    dur=len(r[8].split())/2.6
    gap=None
    if prev: gap=(r[0]-prev).total_seconds()-dur-r[5]/1000
    prev=r[0]
    data.append((words,gap,r[6],r[7],r[2]))
def show(name,sel):
    fa=[d[2] for d in sel]
    if fa: print(f"{name:32s} n={len(fa):4d} p50={st.median(fa):5.0f} p90={sorted(fa)[int(len(fa)*.9)]:5.0f}")
for lo,hi in [(1,2),(3,8),(9,16),(17,30),(31,999)]:
    show(f"first part {lo}-{hi} words",[d for d in data if lo<=d[0]<=hi])
print()
for lo,hi in [(-1e9,10),(10,60),(60,300),(300,1800),(1800,1e9)]:
    for wl,wh in [(1,2),(9,16)]:
        show(f"gap {lo:.0f}-{hi:.0f}s, {wl}-{wh} words",[d for d in data if d[1] is not None and lo<=d[1]<hi and wl<=d[0]<=wh])
print()
prev=None
for r in rows:
    if prev:
        gap=(r[0]-prev[0]).total_seconds()
        if gap>1800 and len(sentences(r[8])[0].split())<=16: print(r[0], f"gap {gap/60:.0f}min waited {r[5]} fa {r[6]} heard {r[7]}", sentences(r[8])[0][:50])
    prev=r
