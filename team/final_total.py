#!/usr/bin/env python3
"""Combine zone_axis harness logs (one JSON line per sample) into the official total.

usage: python team/final_total.py [LOG ...]      (default: team/results/final_*.log)
Total = mean of per-sample score over all 8 SAMPLES; missing samples count 0.
"""
import glob, json, sys
from pathlib import Path

SEED0 = 2026
SAMPLES = ["Au_on_holey_carbon", "MgO_cubes_on_lacey", "MgO_small_cubes", "FeOx_core_shell",
           "nanotubes_on_lacey", "needles_on_holey", "Ag_nanoprisms", "MgO_Au_ZnO_powder"]


def fmt(v, f="%.3f"):
    if v is None:
        return "-"
    return f % v if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v)


def main(argv):
    try:                                             # Windows console / pipe (cp1252) cannot print θ, ü (pc1)
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    paths = argv or sorted(glob.glob(str(Path(__file__).parent / "results" / "final_*.log")))
    if not paths:
        sys.exit("no log files given / found (default team/results/final_*.log)")
    rows = {}
    for p in paths:
        b = Path(p).read_bytes()                     # PowerShell 5.1 writes UTF-16 LE (koord, 0740)
        txt = b.decode("utf-16") if b[:2] in (b"\xff\xfe", b"\xfe\xff") else b.decode("utf-8-sig", errors="replace")
        for n, line in enumerate(txt.splitlines(), 1):
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(r, dict) or "sample" not in r:
                continue
            s = r["sample"]
            if s in rows:
                print("WARN: %s appears again (%s:%d) -> using this last occurrence (prev %s, score %s)"
                      % (s, p, n, rows[s][1], fmt(rows[s][0].get("score"), "%.4f")))
            rows[s] = (r, "%s:%d" % (p, n))
    for s in rows:
        if s not in SAMPLES:
            print("WARN: unknown sample %r ignored for total" % s)

    hdr = "%-20s %5s %5s %8s %6s %6s %7s %7s  %s" % (
        "sample", "seed", "found", "mis_mrad", "focus", "camera", "sec", "score", "error")
    print("\nlogs: " + ", ".join(paths) + "\n" + hdr + "\n" + "-" * len(hdr))
    total = 0.0
    for i, s in enumerate(SAMPLES):
        r = rows.get(s, (None,))[0]
        if r is None:
            print("%-20s %5d %5s %8s %6s %6s %7s %7s  %s" % (s, SEED0 + i, "-", "-", "-", "-", "-", "0", "MISSING (counts 0)"))
            continue
        sc = float(r.get("score") or 0.0)
        total += sc
        print("%-20s %5d %5s %8s %6s %6s %7s %7.4f  %s" % (
            s, SEED0 + i, r.get("found"), fmt(r.get("misorientation_mrad"), "%.1f"), fmt(r.get("focus")),
            fmt(r.get("camera"), "%.2f"), fmt(r.get("seconds"), "%.1f"), sc, r.get("error") or ""))

    print("\nnumune / seed / found / θ mrad / odak / süre s / puan")
    for i, s in enumerate(SAMPLES):
        r = rows.get(s, (None,))[0]
        if r is None:
            print("%s / %d / - / - / - / - / 0 (FEHLT)" % (s, SEED0 + i))
        else:
            print("%s / %d / %s / %s / %s / %s / %.4f" % (
                s, SEED0 + i, r.get("found"), fmt(r.get("misorientation_mrad"), "%.1f"), fmt(r.get("focus")),
                fmt(r.get("seconds"), "%.1f"), float(r.get("score") or 0.0)))

    missing = [s for s in SAMPLES if s not in rows]
    print("\nTOTAL = %.4f  (mean over %d SAMPLES, %d found in logs%s)" % (
        total / len(SAMPLES), len(SAMPLES), len(SAMPLES) - len(missing),
        "; missing as 0: " + ", ".join(missing) if missing else ""))
    print("NOTE: seeds are not in the JSON -- check each run used --samples X --seed <seed column> (2026+i).")


if __name__ == "__main__":
    main(sys.argv[1:])
