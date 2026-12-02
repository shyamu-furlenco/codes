exec(open("t4.py").read().replace("import pickle; pickle.dump", "#"))
exec(open("nb/c05b.py").read(), G)
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.show = lambda: plt.savefig("chart.png", dpi=80)
exec(open("nb/c09.py").read(), G)
