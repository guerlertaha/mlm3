"""DEV ONLY (truth; never imported by the solution): run my_solution.run on SAMPLE/seed; after every log line print the distance of the last image centre to
the nearest particle of the scored material (truth). python diag_track.py SAMPLE SEED MAT"""
import sys, os, json, math, time, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from mlm3 import edmore; edmore.setup()
from mlm3 import zone_axis as za
S, seed, MAT = sys.argv[1], int(sys.argv[2]), sys.argv[3]
m = za.connect(); cfg = m.service.autoscript.server.configuration
spec = importlib.util.spec_from_file_location("my_solution", os.path.join(HERE, "my_solution.py"))
ms = importlib.util.module_from_spec(spec); spec.loader.exec_module(ms)
B = za.ms.build(S); orig = ms.log
def tlog(*a):
    orig(*a)
    try:
        c = json.loads(cfg.get_value("twin.mtruth"))["last"]["centre_nm"]
        ps = [q for q in B.truth(c[0] - 800, c[1] - 800, c[0] + 800, c[1] + 800)["particles"] if q.get("material") == MAT]
        ds = sorted((math.hypot(q["x_nm"] - c[0], q["y_nm"] - c[1]), q) for q in ps) if ps else []
        if ds:
            d, q = ds[0]; print("      [truth] img centre (%.0f, %.0f): nearest %s %.1f nm (size %s), 2nd %.1f nm" % (c[0], c[1], MAT, d, q.get("size_nm", q.get("radius_nm")), ds[1][0] if len(ds) > 1 else -1), flush=True)
        else:
            print("      [truth] no %s within 800 nm" % MAT, flush=True)
    except Exception as e:
        print("      [truth] err", repr(e), flush=True)
L = ms.L; L.log = tlog if hasattr(L, "log") else None
ms.log = tlog
truth0 = za.prepare(m, S, seed); t0 = time.time()
os.makedirs("/tmp/diag_out", exist_ok=True); res = ms.run(m, S, "/tmp/diag_out")
print(json.dumps(za.score_sample(m, S, res, time.time() - t0), default=str))
