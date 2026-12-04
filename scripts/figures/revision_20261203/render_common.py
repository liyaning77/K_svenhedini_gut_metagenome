"""Shared input paths and export options for the revised figures."""
import argparse
import csv
import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "data" / "figure_source_data"
FONT_DIR = Path(os.environ.get("FIGURE_FONT_DIR", REPO / "fonts"))

def read_tsv(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def save_figure(figure, name):
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    figure.savefig(args.output_dir / f"{name}.pdf")
    figure.savefig(args.output_dir / f"{name}.svg")
    figure.savefig(
        args.output_dir / f"{name}.tif", dpi=600, pil_kwargs={"compression": "tiff_lzw"}
    )
    plt.close(figure)
