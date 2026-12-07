from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "outputs"
FIG = ROOT / "reports" / "figures"

GRID_BAND_A = 209.50
GRID_MTF_2018 = 22.5
NIGERIA_COLOR = "#b5171e"
IMPROVE_COLOR = "#2a9d8f"
DECLINE_COLOR = "#e76f51"

plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.grid": True,
    "grid.alpha": 0.25,
    "grid.linestyle": "-",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "font.size": 9,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
})


def mtf_value(frame: pd.DataFrame, metric: str, column: str = "overall") -> float:
    return float(frame.loc[frame["metric"] == metric, column].iloc[0])


def plot_access_trend(panel: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8.6, 5.2))
    peers = [c for c in panel["country"].unique() if c != "Nigeria"]
    cmap = plt.get_cmap("tab10")
    for idx, country in enumerate(peers):
        data = panel[panel["country"] == country].dropna(subset=["access_total"])
        ax.plot(data["year"], data["access_total"], color=cmap(idx % 10),
                lw=1.2, alpha=0.85, label=country)
    nigeria = panel[panel["country"] == "Nigeria"].dropna(subset=["access_total"])
    ax.plot(nigeria["year"], nigeria["access_total"], color=NIGERIA_COLOR, lw=3.0,
            marker="o", ms=3, label="Nigeria", zorder=5)
    last = nigeria.iloc[-1]
    ax.annotate(f"Nigeria {last['access_total']:.0f}% ({int(last['year'])})",
                xy=(last["year"], last["access_total"]),
                xytext=(-95, 8), textcoords="offset points",
                color=NIGERIA_COLOR, fontsize=8, fontweight="bold")
    ax.axvline(2023, color="#555555", lw=1, ls=":")
    ax.text(2023.1, ax.get_ylim()[0] + 2, "2023 fuel-subsidy removal",
            rotation=90, va="bottom", fontsize=7, color="#555555")
    ax.set_title("Access to electricity, % of population (2000-2024)")
    ax.set_xlabel("Year")
    ax.set_ylabel("Population with electricity access (%)")
    ax.set_xlim(2000, 2025)
    ax.legend(ncol=2, fontsize=7.5, loc="lower right", framealpha=0.9)
    fig.tight_layout()
    fig.savefig(FIG / "access_trend_peers.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def plot_urban_rural_gap(panel: pd.DataFrame, benchmark: pd.DataFrame) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))

    nigeria = panel[panel["country"] == "Nigeria"].dropna(subset=["access_urban", "access_rural"])
    ax1.fill_between(nigeria["year"], nigeria["access_rural"], nigeria["access_urban"],
                     color=NIGERIA_COLOR, alpha=0.15)
    ax1.plot(nigeria["year"], nigeria["access_urban"], color=NIGERIA_COLOR, lw=2.2, label="Urban")
    ax1.plot(nigeria["year"], nigeria["access_rural"], color="#2a6f97", lw=2.2, label="Rural")
    last = nigeria.iloc[-1]
    gap = last["access_urban"] - last["access_rural"]
    ax1.annotate(f"{int(last['year'])} gap {gap:.0f} pp",
                 xy=(last["year"], (last["access_urban"] + last["access_rural"]) / 2),
                 xytext=(-88, 0), textcoords="offset points", fontsize=8, color="#333333")
    ax1.set_title("Nigeria: urban vs rural access")
    ax1.set_xlabel("Year")
    ax1.set_ylabel("Access (%)")
    ax1.set_ylim(0, 100)
    ax1.legend(fontsize=8, loc="lower right")

    latest = benchmark.sort_values("access_rural")
    y = np.arange(len(latest))
    ax2.barh(y + 0.19, latest["access_urban"], height=0.38, color=NIGERIA_COLOR, alpha=0.85, label="Urban")
    ax2.barh(y - 0.19, latest["access_rural"], height=0.38, color="#2a6f97", alpha=0.85, label="Rural")
    ax2.set_yticks(y)
    ax2.set_yticklabels(latest["country"], fontsize=8)
    ax2.set_xlim(0, 100)
    ax2.set_xlabel("Access (%), 2022-2024 average")
    ax2.set_title("Urban vs rural access, recent 3-year average")
    ax2.legend(fontsize=8, loc="lower right")

    fig.tight_layout()
    fig.savefig(FIG / "urban_rural_gap.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def plot_state_access(states: pd.DataFrame) -> None:
    data = states.sort_values("access_2024").reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(7.2, 9.6))
    y = np.arange(len(data))
    for i, row in data.iterrows():
        color = IMPROVE_COLOR if row["change_pp"] >= 0 else DECLINE_COLOR
        ax.plot([row["access_2018"], row["access_2024"]], [i, i], color=color, lw=2, alpha=0.7)
        ax.scatter(row["access_2018"], i, color="#9aa0a6", s=22, zorder=3)
        ax.scatter(row["access_2024"], i, color=color, s=34, zorder=4)
    ax.set_yticks(y)
    ax.set_yticklabels(data["state"], fontsize=6.8)
    ax.set_xlim(0, 100)
    ax.set_xlabel("Households with electricity (%)")
    ax.set_title("State electricity access: 2018 vs 2024 (DHS)")
    improved = int((data["change_pp"] > 0).sum())
    declined = int((data["change_pp"] < 0).sum())
    ax.scatter([], [], color="#9aa0a6", label="2018")
    ax.scatter([], [], color=IMPROVE_COLOR, label=f"2024 (improved: {improved})")
    ax.scatter([], [], color=DECLINE_COLOR, label=f"2024 (declined: {declined})")
    ax.legend(loc="lower right", fontsize=8, framealpha=0.9)
    fig.tight_layout()
    fig.savefig(FIG / "state_access_2018_vs_2024.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def plot_selfgen_cost(components: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    labels = components["label"].tolist()
    y = np.arange(len(labels))
    fuel = components["fuel_cost_per_kwh"].to_numpy()
    maintenance = components["maintenance_cost_per_kwh"].to_numpy()
    capital = components["capital_cost_per_kwh"].to_numpy()
    ax.barh(y, fuel, color="#e76f51", label="Fuel")
    ax.barh(y, maintenance, left=fuel, color="#f4a261", label="Maintenance")
    ax.barh(y, capital, left=fuel + maintenance, color="#264653", label="Capital (amortised)")
    for i, row in components.iterrows():
        ax.text(row["levelized_cost_per_kwh"] + 15, i,
                f"NGN {row['levelized_cost_per_kwh']:,.0f}/kWh",
                va="center", fontsize=8, fontweight="bold")
    ax.axvline(GRID_BAND_A, color="#2a9d8f", lw=1.6, ls="--")
    ax.text(GRID_BAND_A + 6, len(labels) - 0.35,
            f"Grid Band A: NGN {GRID_BAND_A:,.0f}/kWh", color="#2a9d8f", fontsize=8)
    ax.axvline(GRID_MTF_2018, color="#888888", lw=1.2, ls=":")
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.set_xlabel("Cost of electricity (NGN per kWh)")
    ax.set_title("Self-generation versus the grid, NGN per kWh")
    ax.set_xlim(0, max(components["levelized_cost_per_kwh"]) * 1.28)
    ax.legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(FIG / "selfgen_cost_vs_grid.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def plot_fuel_sensitivity(sensitivity: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8.4, 4.6))
    petrol = sensitivity[sensitivity["fuel"] == "petrol"].sort_values("price_ngn_per_l")
    diesel = sensitivity[sensitivity["fuel"] == "diesel"].sort_values("price_ngn_per_l")
    ax.plot(petrol["price_ngn_per_l"], petrol["variable_cost_per_kwh"],
            color="#e76f51", lw=2.2, marker="o", ms=3, label="Petrol generator (0.50 L/kWh)")
    ax.plot(diesel["price_ngn_per_l"], diesel["variable_cost_per_kwh"],
            color="#264653", lw=2.2, marker="s", ms=3, label="Diesel generator (0.32 L/kWh)")
    ax.axhline(GRID_BAND_A, color="#2a9d8f", lw=1.6, ls="--")
    ax.text(1010, GRID_BAND_A + 25, f"Grid Band A: NGN {GRID_BAND_A:,.0f}/kWh",
            color="#2a9d8f", fontsize=8)
    ax.scatter([1596.25], [1596.25 * 0.50 * 1.15], color="#e76f51", s=55, zorder=5)
    ax.annotate("NBS petrol\nMay 2026", xy=(1596.25, 1596.25 * 0.50 * 1.15),
                xytext=(-80, 20), textcoords="offset points", fontsize=7.5, color="#e76f51")
    ax.scatter([3277.47], [3277.47 * 0.32 * 1.20], color="#264653", s=55, zorder=5)
    ax.annotate("NBS diesel\nMay 2026", xy=(3277.47, 3277.47 * 0.32 * 1.20),
                xytext=(-70, 14), textcoords="offset points", fontsize=7.5, color="#264653")
    ax.set_title("Fuel price drives the cost of backup power")
    ax.set_xlabel("Fuel price (NGN per litre)")
    ax.set_ylabel("Variable cost (NGN per kWh)")
    ax.legend(fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(FIG / "fuel_sensitivity.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def plot_mtf_reliability(mtf: pd.DataFrame) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))

    outage = mtf_value(mtf, "frequent_unpredictable_outages") * 100
    under8 = mtf_value(mtf, "supply_under_8h_per_day") * 100
    labels = ["Frequent,\nunpredictable outages", "Supply under\n8 hours a day"]
    bars = ax1.bar(labels, [outage, under8], color=["#b5171e", "#e76f51"], width=0.6)
    for bar, value in zip(bars, [outage, under8]):
        ax1.text(bar.get_x() + bar.get_width() / 2, value + 2, f"{value:.0f}%",
                 ha="center", fontsize=10, fontweight="bold")
    ax1.set_ylim(0, 105)
    ax1.set_ylabel("Share of households (%)")
    ax1.set_title("Grid-connected households in the North-West")

    overall = mtf_value(mtf, "backup_spending_share_of_budget") * 100
    urban = mtf_value(mtf, "backup_spending_share_of_budget", "urban") * 100
    rural = mtf_value(mtf, "backup_spending_share_of_budget", "rural") * 100
    labels2 = ["Overall", "Urban", "Rural"]
    bars2 = ax2.bar(labels2, [overall, urban, rural], color=["#888888", "#2a6f97", "#264653"], width=0.6)
    for bar, value in zip(bars2, [overall, urban, rural]):
        ax2.text(bar.get_x() + bar.get_width() / 2, value + 0.3, f"{value:.1f}%",
                 ha="center", fontsize=10, fontweight="bold")
    ax2.set_ylim(0, 16)
    ax2.set_ylabel("% of monthly household spending")
    ax2.set_title("Spending on backup lighting")

    fig.suptitle("North-West Nigeria: unreliable supply and the cost of coping (MTF 2018)",
                 fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIG / "mtf_reliability.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    panel = pd.read_csv(PROCESSED / "national_access_peers.csv")
    benchmark = pd.read_csv(PROCESSED / "peer_benchmark.csv")
    states = pd.read_csv(PROCESSED / "state_access.csv")
    mtf = pd.read_csv(PROCESSED / "mtf_reliability.csv")
    components = pd.read_csv(OUT / "selfgen_cost_components.csv")
    sensitivity = pd.read_csv(OUT / "fuel_sensitivity.csv")

    plot_access_trend(panel)
    plot_urban_rural_gap(panel, benchmark)
    plot_state_access(states)
    plot_selfgen_cost(components)
    plot_fuel_sensitivity(sensitivity)
    plot_mtf_reliability(mtf)
    print("Wrote 6 figures to reports/figures/")


if __name__ == "__main__":
    main()
