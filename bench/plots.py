"""Draw the result charts from results/results.json.

python -m bench.plots --results results/results.json --out results/
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

SURFACE = "#ffffff"
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]  # validated slots 1-4
BLUE_RAMP = ["#eef5fd", "#b9d6f6", "#6fa9ec", "#257de0", "#0f4f99"]

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.edgecolor": GRID,
        "axes.labelcolor": TEXT_2,
        "xtick.color": TEXT_2,
        "ytick.color": TEXT,
        "axes.titlecolor": TEXT,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
    }
)

KIND_ORDER = [
    "CL_RUT", "BR_CPF", "BR_CNPJ", "MX_CURP", "MX_RFC", "MX_CLABE", "AR_CUIT", "AR_CBU",
    "AR_DNI", "CO_NIT", "CO_CC", "PE_RUC", "PE_DNI", "UY_CI", "EMAIL", "PHONE", "CARD",
]  # fmt: skip


def _clean(ax) -> None:
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def overview(report: dict, out: Path) -> None:
    names = list(report["systems"])
    hidden = [report["systems"][n]["recall_valid_only"] * 100 for n in names]
    flagged = [report["systems"][n]["negatives_flagged_rate"] * 100 for n in names]
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.4), gridspec_kw={"wspace": 0.45})
    panels = [
        (axes[0], hidden, "Personal data fully hidden (%)", "higher is better"),
        (axes[1], flagged, "Look-alikes wrongly flagged (%)", "lower is better"),
    ]
    for ax, vals, title, note in panels:
        y = range(len(names))[::-1]
        ax.barh(list(y), vals, height=0.55, color=SERIES[0], edgecolor=SURFACE, linewidth=2)
        for yi, v in zip(y, vals, strict=True):
            ax.text(v + 1.2, yi, f"{v:.1f}", va="center", color=TEXT, fontsize=11)
        ax.set_yticks(list(y), names)
        ax.set_xlim(0, 108)
        ax.set_title(title, loc="left")
        ax.text(0, -0.28, note, transform=ax.transAxes, color=TEXT_2, fontsize=9)
        _clean(ax)
    fig.suptitle(
        f"{report['documents']:,} synthetic documents, {report['gold_spans']:,} personal-data "
        f"spans, {report['negatives']:,} look-alikes",
        x=0.01, ha="left", color=TEXT_2, fontsize=10, y=1.02,
    )  # fmt: skip
    fig.savefig(out / "overview.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def by_kind(report: dict, out: Path) -> None:
    names = list(report["systems"])
    kinds = [k for k in KIND_ORDER if k in report["systems"][names[0]]["by_kind"]]
    grid = [[report["systems"][n]["by_kind"][k]["rate"] * 100 for k in kinds] for n in names]
    cmap = LinearSegmentedColormap.from_list("blue", BLUE_RAMP)
    fig, ax = plt.subplots(figsize=(12, 2.9))
    ax.imshow(grid, cmap=cmap, vmin=0, vmax=100, aspect="auto")
    for i, row in enumerate(grid):
        for j, v in enumerate(row):
            ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=9,
                    color="#ffffff" if v >= 62 else TEXT)  # fmt: skip
    ax.set_xticks(range(len(kinds)), kinds, rotation=45, ha="right", fontsize=9)
    ax.set_yticks(range(len(names)), names)
    ax.set_xticks([x - 0.5 for x in range(1, len(kinds))], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, len(names))], minor=True)
    ax.grid(which="minor", color=SURFACE, linewidth=2)
    ax.tick_params(length=0, which="both")
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title("Share of each kind fully hidden (%), typos included", loc="left")
    fig.savefig(out / "by-kind.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def conditions(report: dict, out: Path) -> None:
    names = list(report["systems"])
    conds = [
        ("with keyword", "by_keyword", "with keyword"),
        ("without keyword", "by_keyword", "without keyword"),
        ("check-digit typo", "by_variant", "typo"),
    ]
    fig, ax = plt.subplots(figsize=(10, 3.6))
    width = 0.19
    for si, name in enumerate(names):
        s = report["systems"][name]
        vals = [s[table][key]["rate"] * 100 for _, table, key in conds]
        xs = [ci + (si - 1.5) * (width + 0.02) for ci in range(len(conds))]
        ax.bar(xs, vals, width=width, color=SERIES[si], edgecolor=SURFACE, linewidth=2, label=name)
        for x, v in zip(xs, vals, strict=True):
            ax.text(x, v + 1.5, f"{v:.0f}", ha="center", fontsize=8.5, color=TEXT)
    ax.set_xticks(range(len(conds)), [c for c, _, _ in conds])
    ax.set_ylim(0, 110)
    ax.set_ylabel("fully hidden (%)")
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, ncol=4, loc="upper left", bbox_to_anchor=(0, 1.13))
    ax.set_title("Where each tool loses data", loc="left", pad=28)
    fig.savefig(out / "conditions.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results/results.json")
    ap.add_argument("--out", default="results")
    args = ap.parse_args()
    report = json.loads(Path(args.results).read_text("utf-8"))
    out = Path(args.out)
    overview(report, out)
    by_kind(report, out)
    conditions(report, out)
    print(f"charts written to {out}/")


if __name__ == "__main__":
    main()
