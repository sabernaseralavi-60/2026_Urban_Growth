"""Research workflow flowchart for the Methods section. Built with matplotlib (the system's
Graphviz `dot` binary is broken - missing a Windows CRT DLL - so this avoids that dependency
entirely rather than requiring the user to fix a system install)."""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

from common import FIGURES_DIR, ensure_results_dirs

STAGE_COLOR = {
    "design": "#e8eef5",
    "data": "#eaf3ea",
    "process": "#fbf2e0",
    "validate": "#f5e9e6",
    "output": "#e9e3f2",
}


def box(ax, xy, w, h, text, color, fontsize=9.5):
    x, y = xy
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        linewidth=1.1, edgecolor="#3a3a3a", facecolor=color,
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fontsize)
    return dict(bottom=(x + w / 2, y), top=(x + w / 2, y + h),
                left=(x, y + h / 2), right=(x + w, y + h / 2), cx=x + w / 2)


def arrow(ax, start, end):
    a = FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=13,
                         linewidth=1.1, color="#3a3a3a", shrinkA=2, shrinkB=2,
                         connectionstyle="arc3,rad=0.0")
    ax.add_patch(a)


def build():
    fig, ax = plt.subplots(figsize=(10, 9.2))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 9.2)
    ax.axis("off")

    # Stage 1: research design
    s1 = box(ax, (2.0, 8.0), 6.0, 0.95, "Research design\nFour provincial capitals selected on a priori\ntopographic openness: Kerman, Yazd vs. Shiraz, Hamedan", STAGE_COLOR["design"], 9)

    # Stage 2: four parallel data streams
    y2 = 6.15
    w2, h2 = 2.2, 1.45
    xs = [0.25, 2.65, 5.05, 7.45]
    labels2 = [
        "Terrain\nSRTM 90 m elevation\n225 pts/city\n(Open Topo Data API)",
        "Population\nSCI census\n1385/1390/1395;\nlog-linear outlook\nfor 1400/1405",
        "Built-up extent\nGHS-UCDB R2024A\nUrban Centre Area,\n5 epochs, w/ polygons",
        "Transport\nOSM road network +\ntransit stops\n(Overpass API, live)",
    ]
    s2 = [box(ax, (x, y2), w2, h2, lab, STAGE_COLOR["data"], 8.2) for x, lab in zip(xs, labels2)]
    for b in s2:
        arrow(ax, s1["bottom"], b["top"])

    # Stage 3: processing
    y3 = 4.35
    p1 = box(ax, (0.25, y3), 2.2, 1.15, "Topographic\nconstraint index\n(quantitative, continuous)", STAGE_COLOR["process"], 8.2)
    p2 = box(ax, (2.65, y3), 5.0, 1.15, "Density and sprawl indices\nLCR / PGR (Angel et al. 2011),\ncore period (1385-1395) reported separately from outlook (1400-1405)", STAGE_COLOR["process"], 8.4)
    p3 = box(ax, (7.75, y3), 2.0, 1.15, "Transit service\narea analysis\n(400 m / 800 m\nwalking buffers)", STAGE_COLOR["process"], 8.2)

    arrow(ax, s2[0]["bottom"], p1["top"])
    arrow(ax, s2[1]["bottom"], p2["top"])
    arrow(ax, s2[2]["bottom"], p2["top"])
    arrow(ax, s2[3]["bottom"], p3["top"])

    # Stage 4: validation
    y4 = 2.75
    v1 = box(ax, (2.65, y4), 5.0, 1.05, "Independent validation\nLandsat 5/7/8/9 + Sentinel-2 built-up classification\n(non-interactive, service-account GEE)", STAGE_COLOR["validate"], 8.4)
    arrow(ax, p1["bottom"], v1["top"])
    arrow(ax, p2["bottom"], v1["top"])
    arrow(ax, p3["bottom"], v1["top"])

    # Stage 5: results/discussion/policy
    y5 = 0.85
    w5 = 2.6
    o1 = box(ax, (0.7, y5), w5, 1.15, "Results\nfour comparative\nfigures, seven tables", STAGE_COLOR["output"], 8.6)
    o2 = box(ax, (3.7, y5), w5, 1.15, "Discussion\nfour research\nquestions addressed", STAGE_COLOR["output"], 8.6)
    o3 = box(ax, (6.7, y5), w5, 1.15, "Policy packages\ncity-type-specific\nrecommendations", STAGE_COLOR["output"], 8.6)

    arrow(ax, v1["bottom"], o1["top"])
    arrow(ax, v1["bottom"], o2["top"])
    arrow(ax, v1["bottom"], o3["top"])

    plt.tight_layout()
    return fig


if __name__ == "__main__":
    ensure_results_dirs()
    fig = build()
    out = FIGURES_DIR / "fig0_workflow.png"
    fig.savefig(out, dpi=300, bbox_inches="tight")
    print(f"Wrote {out}")
