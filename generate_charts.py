import json
import math
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

os.makedirs("figures", exist_ok=True)

with open("demo-results.json", "r", encoding="utf-8") as f:
    res = json.load(f)

data = res["Data"]
results = res["Results"]

# 1. Verify scenario totals against demo-results.json
print("=== VERIFIED SCENARIO RESULTS ===")
for r in results:
    print(f"{r['Scenario']:24s} | Demand={r['Demand']:3d} | Served={r['Served']:3d} | "
          f"Unserved={r['Unserved']:3d} | NoRoute={r['NoRoute']:3d} | CapGap={r['CapacityGap']:3d}")

# 2. Sensitivity analysis calculations
def site_capacity(site, days, area_pp=4.0, water_ppd=15.0, ppt=20):
    space = math.floor(site["AreaM2"] / area_pp)
    water = math.floor((site["StoredLitres"] / days + site["DailyLitres"]) / water_ppd)
    toilets = site["Toilets"] * ppt
    places = min(space, water, toilets)
    return space, water, toilets, places

print("\n=== PLANNING HORIZON SENSITIVITY (Baseline 25%, Demand=134) ===")
days_list = [1, 2, 3, 5, 7, 10]
gic_places_by_day = []
ash_places_by_day = []
unserved_by_day = []
for d in days_list:
    g = site_capacity(data["Sites"][0], d)
    a = site_capacity(data["Sites"][1], d)
    tot = g[3] + a[3]
    uns = max(0, 134 - tot)
    gic_places_by_day.append(g[3])
    ash_places_by_day.append(a[3])
    unserved_by_day.append(uns)
    print(f"Days={d:2d} | GIC(S={g[0]},W={g[1]},T={g[2]})={g[3]:3d} | Ashram={a[3]:2d} | Total={tot:3d} | Unserved={uns:2d}")

print("\n=== DEMAND RATE SENSITIVITY (3-day horizon, Total Cap=100) ===")
pct_list = [10, 15, 20, 25, 30, 40, 50]
for p in pct_list:
    dc = math.ceil(286 * p / 100.0)
    dm = math.ceil(246 * p / 100.0)
    tot_d = dc + dm
    served = min(tot_d, 100)
    uns = tot_d - served
    print(f"p={p:2d}% | Chunni={dc:3d} | Mangoli={dm:3d} | Total={tot_d:3d} | Served={served:3d} | CapGap={uns:3d}")

print("\n=== WALKING THRESHOLD SENSITIVITY (Baseline 25%, Demand=134) ===")
# Routes: C->G=18, M->G=20, C->A=28, M->A=30
tmax_list = [15, 18, 20, 25, 28, 30, 40, 60]
tmax_served = []
tmax_noroute = []
tmax_capgap = []
for tm in tmax_list:
    c_g = 18 <= tm
    m_g = 20 <= tm
    c_a = 28 <= tm
    m_a = 30 <= tm
    # Priority: Chunni (72) first, then Mangoli (62)
    rem_g, rem_a = 60, 40
    c_need, m_need = 72, 62
    c_reach = c_g or c_a
    m_reach = m_g or m_a
    # Chunni served
    c_srv = 0
    if c_g:
        take = min(c_need - c_srv, rem_g)
        c_srv += take; rem_g -= take
    if c_a:
        take = min(c_need - c_srv, rem_a)
        c_srv += take; rem_a -= take
    # Mangoli served
    m_srv = 0
    if m_g:
        take = min(m_need - m_srv, rem_g)
        m_srv += take; rem_g -= take
    if m_a:
        take = min(m_need - m_srv, rem_a)
        m_srv += take; rem_a -= take
    srv = c_srv + m_srv
    nr = (0 if c_reach else c_need) + (0 if m_reach else m_need)
    cg = 134 - srv - nr
    tmax_served.append(srv)
    tmax_noroute.append(nr)
    tmax_capgap.append(cg)
    print(f"Tmax={tm:2d} min | Served={srv:3d} | NoRoute={nr:3d} | CapGap={cg:3d}")

# Configure clean IEEE-style matplotlib typography
plt.rcParams.update({
    "font.family": "serif",
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.labelsize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 8,
    "figure.dpi": 300,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "grid.linestyle": "--",
})

# CHART 1: Shelter Capacity Comparison by Resource Constraint
fig, ax = plt.subplots(figsize=(5.2, 2.8))
sites = ["GIC Ukhimath", "Bharat Sewa Ashram"]
space_vals = [100, 50]
water_vals = [60, 60]
toilet_vals = [80, 40]
eff_vals = [60, 40]

x = np.arange(len(sites))
w = 0.19
b1 = ax.bar(x - 1.5*w, space_vals, w, label="Floor Space (4 m²/p)", color="#4c72b0")
b2 = ax.bar(x - 0.5*w, water_vals, w, label="Water (15 L/p/day, 3d)", color="#55a868")
b3 = ax.bar(x + 0.5*w, toilet_vals, w, label="Sanitation (20 p/toilet)", color="#dd8452")
b4 = ax.bar(x + 1.5*w, eff_vals, w, label="Effective Capacity (min)", color="#2f3e46", hatch="//")

for bars in [b1, b2, b3, b4]:
    for bar in bars:
        h = bar.get_height()
        ax.annotate(f"{int(h)}", xy=(bar.get_x() + bar.get_width()/2, h),
                    xytext=(0, 2), textcoords="offset points", ha="center", va="bottom", fontsize=7.5)

ax.set_ylabel("Capacity (people)")
ax.set_title("Modeled Shelter Capacity by Resource Constraint (3-Day Horizon)")
ax.set_xticks(x)
ax.set_xticklabels(sites)
ax.set_ylim(0, 118)
ax.legend(loc="upper right", frameon=True, ncol=2, fontsize=7.5)
plt.tight_layout()
plt.savefig("figures/fig_shelter_capacity.pdf")
plt.savefig("figures/fig_shelter_capacity.png")
plt.close()

# CHART 2: Scenario Comparison
fig, ax = plt.subplots(figsize=(5.5, 3.0))
scen_names = ["Low\ndemand\n(10%)", "Baseline\n(25%)", "Chunni\nclosed\n(25%)", "GIC\nclosed\n(25%)", "High\ndemand\n(50%)"]
served_v = np.array([r["Served"] for r in results])
noroute_v = np.array([r["NoRoute"] for r in results])
capgap_v = np.array([r["CapacityGap"] for r in results])

x = np.arange(len(scen_names))
p1 = ax.bar(x, served_v, 0.52, label="Served", color="#2a9d8f")
p2 = ax.bar(x, noroute_v, 0.52, bottom=served_v, label="Unserved (No Eligible Route)", color="#e76f51")
p3 = ax.bar(x, capgap_v, 0.52, bottom=served_v + noroute_v, label="Unserved (Capacity Gap)", color="#e9c46a")

for i in range(len(x)):
    tot = served_v[i] + noroute_v[i] + capgap_v[i]
    ax.annotate(f"D={tot}", xy=(x[i], tot), xytext=(0, 3), textcoords="offset points",
                ha="center", va="bottom", fontsize=7.5, fontweight="bold")
    if served_v[i] > 0:
        ax.text(x[i], served_v[i]/2, f"{served_v[i]}", ha="center", va="center", color="white", fontsize=7.5, fontweight="bold")
    if noroute_v[i] > 0:
        ax.text(x[i], served_v[i] + noroute_v[i]/2, f"{noroute_v[i]}", ha="center", va="center", color="white", fontsize=7.5, fontweight="bold")
    if capgap_v[i] > 0:
        ax.text(x[i], served_v[i] + noroute_v[i] + capgap_v[i]/2, f"{capgap_v[i]}", ha="center", va="center", color="#222", fontsize=7.5, fontweight="bold")

ax.set_ylabel("People")
ax.set_title("Ukhimath Pilot: Demand, Allocation, and Unserved Breakdown")
ax.set_xticks(x)
ax.set_xticklabels(scen_names)
ax.set_ylim(0, 300)
ax.legend(loc="upper left", frameon=True, fontsize=7.5)
plt.tight_layout()
plt.savefig("figures/fig_scenario_comparison.pdf")
plt.savefig("figures/fig_scenario_comparison.png")
plt.close()

# CHART 3: Sensitivity Analysis (2 panels)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.8, 2.7))

# Panel A: Planning Horizon
ax1.plot(days_list, gic_places_by_day, "o-", color="#264653", label="GIC Ukhimath cap.")
ax1.plot(days_list, ash_places_by_day, "s--", color="#2a9d8f", label="Ashram cap.")
ax1.plot(days_list, unserved_by_day, "^-", color="#e76f51", label="Unserved (at D=134)")
ax1.set_xlabel("Planning Horizon (days)")
ax1.set_ylabel("People")
ax1.set_title("(a) Planning Horizon Sensitivity")
ax1.set_xticks(days_list)
ax1.set_ylim(0, 95)
ax1.legend(loc="center right", fontsize=7)

# Panel B: Walking Threshold
ax2.plot(tmax_list, tmax_served, "o-", color="#2a9d8f", label="Served")
ax2.plot(tmax_list, tmax_noroute, "s--", color="#e76f51", label="No Eligible Route")
ax2.plot(tmax_list, tmax_capgap, "^:", color="#d4a373", label="Capacity Gap")
ax2.set_xlabel("Max Walking Time Threshold (min)")
ax2.set_ylabel("People")
ax2.set_title("(b) Walking Threshold Sensitivity")
ax2.set_ylim(-5, 145)
ax2.legend(loc="center right", fontsize=7)

plt.tight_layout()
plt.savefig("figures/fig_sensitivity_analysis.pdf")
plt.savefig("figures/fig_sensitivity_analysis.png")
plt.close()
print("\nCharts generated successfully in figures/.")
