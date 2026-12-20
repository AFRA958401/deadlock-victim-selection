"""Draw Figure 1 (overview of the evaluation methodology). Usage: python analysis/methodology_figure.py"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = Path(__file__).resolve().parents[1] / "results/figures/paper_fig1_methodology.png"
BLUE, INK, INK2, FILL = "#257de0", "#191919", "#555555", "#eef4fc"
STEPS = [
    ("M1  Specify", "Exact factors, normalisers,\nedge cases and provable\nproperties of each policy"),
    ("M2  Anchor", "Any extended model must\nreproduce the base model\nbyte-for-byte first"),
    ("M3  Validate", "Hand-traced cases,\nindependent oracles,\nper-tick invariants"),
    ("M4  Freeze and test", "Plan hashed before data;\npaired clusters, Holm,\nbootstrap CI, equivalence"),
    ("M5  Explain", "Decision agreement and\ncounterfactual components\n(detector, restart, costs)"),
    ("M6  Transfer", "Same policy code on a\nreal DBMS lock manager\nwith a native baseline"),
    ("M7  Release", "One command regenerates\nevery dataset, table and\nfigure with byte checks"),
]


def main():
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    ax.set_xlim(0, 100); ax.set_ylim(0, 48); ax.axis("off")
    w, h = 22.0, 15.5
    pos = [(1.5, 27), (26.5, 27), (51.5, 27), (76.5, 27), (76.5, 4.5), (51.5, 4.5), (26.5, 4.5)]
    for (title, body), (x, y) in zip(STEPS, pos):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.6",
                                    linewidth=1.2, edgecolor=BLUE, facecolor=FILL))
        ax.text(x + w / 2, y + h - 3.0, title, ha="center", va="center", fontsize=8.2, color=INK, fontweight="bold")
        ax.text(x + w / 2, y + h / 2 - 2.6, body, ha="center", va="center", fontsize=6.9, color=INK2, linespacing=1.25)
    def arrow(p, q):
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=12, linewidth=1.3, color="#6a6a6a"))
    for i in range(3):
        arrow((pos[i][0] + w + 0.6, pos[i][1] + h / 2), (pos[i + 1][0] - 0.6, pos[i + 1][1] + h / 2))
    arrow((pos[3][0] + w / 2, pos[3][1] - 0.6), (pos[4][0] + w / 2, pos[4][1] + h + 0.6))
    arrow((pos[4][0] - 0.6, pos[4][1] + h / 2), (pos[5][0] + w + 0.6, pos[5][1] + h / 2))
    arrow((pos[5][0] - 0.6, pos[5][1] + h / 2), (pos[6][0] + w + 0.6, pos[6][1] + h / 2))
    ax.text(50, 46.5, "Validation-anchored evaluation methodology for deadlock victim-selection policies",
            ha="center", va="center", fontsize=8.6, color=INK)
    fig.tight_layout()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=300)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
