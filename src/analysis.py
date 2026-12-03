"""Analyse NHS Scotland cancer waiting times against the 31-day and 62-day standards.

Steps:
1. Load the PHS data (data/raw) or the synthetic sample (data/sample).
2. Put both standards into one tidy table.
3. Work out % of patients treated within target, by quarter, board and cancer type.
4. Save tables (outputs/*.csv) and charts (outputs/*.png).

Usage:
    python src/analysis.py            # uses real data if downloaded, else the sample
    python src/analysis.py --sample   # force the synthetic sample
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from boards import HEALTH_BOARDS, TARGET_PCT

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
SAMPLE_DIR = ROOT / "data" / "sample"
OUT_DIR = ROOT / "outputs"


# ---------------------------------------------------------------- loading
def _find_col(columns, must_have, must_not=()):
    for col in columns:
        low = col.lower()
        if all(m in low for m in must_have) and not any(n in low for n in must_not):
            return col
    return None


def to_quarter(value) -> str:
    """Turn '2023Q1', 202301 (month) or '2023-01' into '2023Q1'."""
    text = str(value).strip()
    if "Q" in text.upper():
        return text.upper()
    digits = "".join(ch for ch in text if ch.isdigit())
    year, month = int(digits[:4]), int(digits[4:6])
    return f"{year}Q{(month - 1) // 3 + 1}"


def tidy(df: pd.DataFrame) -> pd.DataFrame:
    """Return long table: Quarter, HB, CancerType, Standard, Eligible, WithinTarget."""
    cols = list(df.columns)
    period = _find_col(cols, ["quarter"], ["qf"]) or _find_col(cols, ["month"], ["qf"])
    hb = "HB" if "HB" in cols else _find_col(cols, ["hb"], ["qf", "name"])
    ctype = _find_col(cols, ["cancertype"], ["qf"])
    if not (period and hb and ctype):
        raise ValueError(f"Could not find period/board/cancer columns in {cols}")

    parts = []
    for days in ("31", "62"):
        eligible = _find_col(cols, ["eligible", days], ["within", "qf"])
        within = _find_col(cols, ["within", days], ["qf"])
        if eligible and within:
            part = df[[period, hb, ctype, eligible, within]].copy()
            part.columns = ["Quarter", "HB", "CancerType", "Eligible", "WithinTarget"]
            part["Standard"] = f"{days}-day"
            parts.append(part)
    if not parts:
        raise ValueError("No 31-day or 62-day columns found.")

    out = pd.concat(parts, ignore_index=True)
    out["Quarter"] = out["Quarter"].map(to_quarter)
    out = out[out["HB"].isin(HEALTH_BOARDS)]                    # keep the 14 boards only
    out = out[~out["CancerType"].str.lower().str.contains("all")]  # drop "All cancer types" rows
    for c in ("Eligible", "WithinTarget"):
        out[c] = pd.to_numeric(out[c], errors="coerce")
    out = out.dropna(subset=["Eligible", "WithinTarget"])
    out = out[out["Eligible"] > 0]
    out["Board"] = out["HB"].map(HEALTH_BOARDS)
    return out


def load(force_sample: bool = False) -> tuple[pd.DataFrame, str]:
    raw_files = sorted(RAW_DIR.glob("*.csv")) if RAW_DIR.exists() else []
    if raw_files and not force_sample:
        frames = []
        for f in raw_files:
            try:
                frames.append(tidy(pd.read_csv(f)))
            except ValueError:
                continue  # resource without the columns we need
        if frames:
            return pd.concat(frames, ignore_index=True).drop_duplicates(), "Public Health Scotland open data"
    sample = SAMPLE_DIR / "synthetic_cancer_waiting_times.csv"
    if not sample.exists():
        raise FileNotFoundError("Run `python src/make_sample_data.py` or `python src/fetch_data.py` first.")
    return tidy(pd.read_csv(sample)), "SYNTHETIC sample data"


# ---------------------------------------------------------------- metrics
def pct_within(df: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    """% treated within target. Sum counts first, then divide (fair across board sizes)."""
    g = df.groupby(by, as_index=False)[["Eligible", "WithinTarget"]].sum()
    g["PctWithinTarget"] = (100 * g["WithinTarget"] / g["Eligible"]).round(1)
    g["MetTarget"] = g["PctWithinTarget"] >= TARGET_PCT
    return g


# ---------------------------------------------------------------- charts
def chart_national_trend(df, label, path):
    t = pct_within(df, ["Standard", "Quarter"])
    fig, ax = plt.subplots(figsize=(11, 5))
    for std, grp in t.groupby("Standard"):
        ax.plot(grp["Quarter"], grp["PctWithinTarget"], marker="o", ms=3, label=std)
    ax.axhline(TARGET_PCT, color="red", ls="--", lw=1, label=f"{TARGET_PCT:.0f}% standard")
    ax.set_title(f"Scotland: % of patients treated within target\n({label})")
    ax.set_ylabel("% within target")
    ticks = t["Quarter"].unique()[::4]
    ax.set_xticks(ticks)
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def chart_board_heatmap(df, label, path, standard="62-day"):
    yearly = pct_within(df[df["Standard"] == standard].assign(Year=lambda d: d["Quarter"].str[:4]),
                        ["Board", "Year"])
    pivot = yearly.pivot(index="Board", columns="Year", values="PctWithinTarget")
    pivot = pivot.loc[pivot.mean(axis=1).sort_values().index]
    fig, ax = plt.subplots(figsize=(10, 6.5))
    im = ax.imshow(pivot.values, cmap="RdYlGn", vmin=60, vmax=100, aspect="auto")
    ax.set_xticks(range(pivot.shape[1]), pivot.columns)
    ax.set_yticks(range(pivot.shape[0]), pivot.index)
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            v = pivot.values[i, j]
            if pd.notna(v):
                ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=8)
    fig.colorbar(im, ax=ax, label="% within target")
    ax.set_title(f"{standard} standard by Health Board and year\n({label})")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def chart_cancer_types(df, label, path, standard="62-day"):
    t = pct_within(df[df["Standard"] == standard], ["CancerType"]).sort_values("PctWithinTarget")
    fig, ax = plt.subplots(figsize=(9, 5.5))
    colours = ["#2e7d32" if m else "#c62828" for m in t["MetTarget"]]
    ax.barh(t["CancerType"], t["PctWithinTarget"], color=colours)
    ax.axvline(TARGET_PCT, color="black", ls="--", lw=1)
    ax.set_xlim(50, 100)
    ax.set_xlabel("% within target (all years)")
    ax.set_title(f"{standard} standard by cancer type\n({label})")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- main
def run(force_sample: bool = False) -> dict:
    OUT_DIR.mkdir(exist_ok=True)
    df, label = load(force_sample)
    print(f"Loaded {len(df):,} rows from {label}")

    tables = {
        "national_by_quarter": pct_within(df, ["Standard", "Quarter"]),
        "board_by_quarter": pct_within(df, ["Standard", "Board", "Quarter"]),
        "cancer_type_summary": pct_within(df, ["Standard", "CancerType"]),
        "board_summary": pct_within(df, ["Standard", "Board"]),
    }
    for name, table in tables.items():
        table.to_csv(OUT_DIR / f"{name}.csv", index=False)

    chart_national_trend(df, label, OUT_DIR / "national_trend.png")
    chart_board_heatmap(df, label, OUT_DIR / "board_heatmap_62day.png")
    chart_cancer_types(df, label, OUT_DIR / "cancer_types_62day.png")

    latest = tables["national_by_quarter"].sort_values("Quarter").groupby("Standard").tail(1)
    print("\nLatest quarter, Scotland:")
    print(latest[["Standard", "Quarter", "PctWithinTarget"]].to_string(index=False))
    worst = tables["board_summary"].query("Standard == '62-day'").nsmallest(3, "PctWithinTarget")
    print("\nLowest 62-day performance (all years):")
    print(worst[["Board", "PctWithinTarget"]].to_string(index=False))
    return tables


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", action="store_true", help="use the synthetic sample")
    run(parser.parse_args().sample)
