import sys; sys.path.insert(0,'imp'); from evalp import *
X=prep(FT,COLS).to_numpy(); out={}
for m in MODELS:
    for tm in [(7,),(7,8),(7,8,9)]:
        r=run(X,m,tm); out[(m,tm)]=r; print(m,tm,fmt(summary(r)),flush=True)
    b=out[(m,(7,))]
    for tm in [(7,8),(7,8,9)]:
        r=out[(m,tm)]; print(f'  {m} {tm} vs July-only: top10 better in {sum(a["p10"]>c["p10"] for a,c in zip(r,b))}/12, top5 {sum(a["p5"]>c["p5"] for a,c in zip(r,b))}/12, top20 {sum(a["p20"]>c["p20"] for a,c in zip(r,b))}/12, cust top10 {sum(a["cp10"]>c["cp10"] for a,c in zip(r,b))}/12')
    for tm in [(7,),(7,8)]: print('  OOT test Sep, train',tm,m,fmt(oot(X,m,tm)))
