exec(open("t2.py").read().replace('pickle.dump', '#'))
import time; t = time.time(); exec(open("nb/c07.py").read(), G); print(f"c07 {time.time()-t:.0f}s")
import pickle; pickle.dump({x: G[x] for x in ["PART_A", "BY_WIN", "PART_B", "B"]}, open("data/partAB.pkl", "wb"))
