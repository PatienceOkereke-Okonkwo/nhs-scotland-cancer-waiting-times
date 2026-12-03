"""Create a SYNTHETIC sample in the same shape as the PHS quarterly data.

This lets the pipeline and tests run without internet access.
The numbers are made up. Do not use them for any real conclusion.

Usage:
    python src/make_sample_data.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from boards import HEALTH_BOARDS

SAMPLE_DIR = Path(__file__).resolve().parents[1] / "data" / "sample"

CANCER_TYPES = [
    "Breast", "Cervical", "Colorectal", "Head and Neck", "Lung",
    "Lymphoma", "Melanoma", "Ovarian", "Upper GI", "Urological",
]

# Rough relative board size (bigger boards = more referrals).
BOARD_SIZE = {
    "S08000031": 10, "S08000024": 8, "S08000032": 6, "S08000020": 5,
    "S08000030": 4, "S08000029": 3.5, "S08000015": 3.5, "S08000022": 3,
    "S08000019": 2.8, "S08000017": 1.5, "S08000016": 1.1,
    "S08000028": 0.3, "S08000025": 0.2, "S08000026": 0.2,
}


def make_sample(start_year: int = 2018, end_year: int = 2025, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    quarters = [f"{y}Q{q}" for y in range(start_year, end_year + 1) for q in range(1, 5)]
    rows = []
    for qi, quarter in enumerate(quarters):
        # Performance dips after 2020 (pandemic) and recovers slowly.
        dip = 6 if quarter >= "2020Q2" else 0
        for hb in HEALTH_BOARDS:
            board_effect = rng.normal(0, 1.5)
            for ct in CANCER_TYPES:
                eligible31 = max(1, int(rng.poisson(BOARD_SIZE[hb] * 12)))
                eligible62 = max(1, int(eligible31 * rng.uniform(0.6, 0.8)))
                p31 = np.clip(rng.normal(96.5 - dip * 0.3 + board_effect, 2.0), 70, 100) / 100
                p62 = np.clip(rng.normal(88 - dip - 0.15 * qi * (dip > 0) + board_effect
                                         - (4 if ct in ("Urological", "Colorectal") else 0), 4.0), 40, 100) / 100
                rows.append({
                    "Quarter": quarter,
                    "HB": hb,
                    "CancerType": ct,
                    "NumberOfEligibleReferrals31DayStandard": eligible31,
                    "NumberOfEligibleReferralsTreatedWithin31Days": int(round(eligible31 * p31)),
                    "NumberOfEligibleReferrals62DayStandard": eligible62,
                    "NumberOfEligibleReferralsTreatedWithin62Days": int(round(eligible62 * p62)),
                })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    df = make_sample()
    out = SAMPLE_DIR / "synthetic_cancer_waiting_times.csv"
    df.to_csv(out, index=False)
    print(f"Wrote {len(df):,} synthetic rows to {out}")
