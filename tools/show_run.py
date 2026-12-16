"""Save the HRTEM images (.npy) of a zone-axis run as PNG next to them, with their FFT.

    python tem_zone_axis/show_run.py                      # newest .npy under zone_axis_runs
    python tem_zone_axis/show_run.py zone_axis_runs_v2    # another run folder
    python tem_zone_axis/show_run.py path/to/image.npy    # one image
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def show(path):
    img = np.load(path).astype(float)
    lo, hi = np.percentile(img, [1, 99])
    fft = np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(img - img.mean()))))
    flo, fhi = np.percentile(fft, [50, 99.9])
    fig, ax = plt.subplots(1, 2, figsize=(12, 6))
    ax[0].imshow(img, cmap="gray", vmin=lo, vmax=hi)
    ax[0].set_title(path.name, fontsize=9)
    ax[1].imshow(fft, cmap="magma", vmin=flo, vmax=fhi)
    ax[1].set_title("FFT (Gitterreflexe = Punkte)", fontsize=9)
    for a in ax:
        a.axis("off")
    out = path.with_suffix(".png")
    fig.tight_layout()
    fig.savefig(out, dpi=100)
    plt.close(fig)
    print(out)


arg = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("zone_axis_runs")
files = [arg] if arg.suffix == ".npy" else [max(arg.rglob("*.npy"), key=lambda p: p.stat().st_mtime)]
for f in files:
    show(f)
