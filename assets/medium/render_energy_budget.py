"""Render the article's illustrative energy budget, not a race benchmark."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


OUTPUT = Path(__file__).resolve().parent
ENERGY_MJ = (3.15 - 0.45 - 0.10) * 0.96
DURATION_S = 12.0
BURST_KW = 350.0
BURST_S = ENERGY_MJ * 1000 / BURST_KW
SPREAD_KW = ENERGY_MJ * 1000 / DURATION_S
assert abs(BURST_KW * BURST_S / 1000 - ENERGY_MJ) < 1e-12
assert abs(SPREAD_KW * DURATION_S / 1000 - ENERGY_MJ) < 1e-12

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13})
fig, ax = plt.subplots(figsize=(12, 7.2), dpi=180)
fig.patch.set_facecolor("#fafbfc")
ax.set_facecolor("#fafbfc")
fig.subplots_adjust(left=.10, right=.96, top=.74, bottom=.24)
fig.text(.10, .93, "FORMULA 1 ENERGY MANAGEMENT", fontsize=12,
         color="#56616b", weight="bold")
fig.text(.10, .865, "A 12-second deployment decision", fontsize=26,
         color="#141b22", weight="bold")
fig.text(.10, .805, "2.496 MJ available for deployment in both examples", fontsize=14,
         color="#56616b")

ax.fill_between([0, BURST_S], BURST_KW, color="#e3494b", alpha=.10)
ax.fill_between([0, DURATION_S], SPREAD_KW, color="#008678", alpha=.10)
ax.plot([0, BURST_S, BURST_S, DURATION_S], [BURST_KW, BURST_KW, 0, 0],
        color="#d5353d", linewidth=3, label="Early allocation")
ax.plot([0, DURATION_S], [SPREAD_KW, SPREAD_KW], color="#007f73",
        linewidth=3, linestyle="--", label="Even allocation")
ax.text(.3, 365, f"{BURST_KW:g} kW for {BURST_S:.2f} s",
        color="#b92830", fontsize=14, weight="bold")
ax.text(8.0, 225, f"{SPREAD_KW:g} kW for {DURATION_S:g} s",
        color="#006b62", fontsize=14, weight="bold")
ax.annotate("Allocated budget spent", xy=(BURST_S, 20), xytext=(8.0, 80),
            color="#56616b", fontsize=12,
            arrowprops={"arrowstyle": "->", "color": "#78838d"})
ax.set(xlim=(0, 12), ylim=(-8, 400), xlabel="Time along the straight (s)",
       ylabel="Delivered power (kW)")
ax.set_xticks(np.arange(0, 13, 2))
ax.set_yticks([0, 100, 200, 300, 400])
ax.grid(axis="y", color="#dde2e6", linewidth=.8)
ax.set_axisbelow(True)
for name in ["top", "right"]:
    ax.spines[name].set_visible(False)
for name in ["left", "bottom"]:
    ax.spines[name].set_color("#c3cbd2")
ax.tick_params(colors="#56616b")
ax.xaxis.label.set_color("#35414b")
ax.yaxis.label.set_color("#35414b")
fig.text(.10, .12, "Area under each power curve = deployed energy", fontsize=13,
         color="#141b22", weight="bold")
fig.text(.10, .077, "This illustration assumes zero regeneration and thermal derating.",
         fontsize=11, color="#56616b")
fig.text(.10, .038, "RACE ENERGY ORCHESTRATOR  /  Illustrative model assumptions",
         fontsize=10, color="#56616b")
fig.savefig(OUTPUT / "energy-budget.png", facecolor=fig.get_facecolor())
plt.close(fig)
print(f"{ENERGY_MJ:.3f} MJ; {BURST_S:.5f} s; {SPREAD_KW:.3f} kW")
