exec(open('fa.py').read().split("def show")[0])
import collections
# expected by words: median fa per word bucket
def bucket(w): return min(w//4,8)
med=collections.defaultdict(list)
for d in data: med[bucket(d[0])].append(d[2])
med={k:st.median(v) for k,v in med.items()}
for name,lo,hi in [("gap<5min",-1e9,300),("5-30min",300,1800),("30-120min",1800,7200),(">2h",7200,1e9)]:
    sel=[d for d in data if d[1] is not None and lo<=d[1]<hi]
    ratio=[d[2]/med[bucket(d[0])] for d in sel]
    slow=sum(1 for d in sel if d[2]>med[bucket(d[0])]+150)
    print(f"{name:10s} n={len(sel):4d} ratio p50={st.median(ratio):.2f} p90={sorted(ratio)[int(len(ratio)*.9)]:.2f}  >150ms over usual: {slow} ({100*slow/len(sel):.0f}%)")
