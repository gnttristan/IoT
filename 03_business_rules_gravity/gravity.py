from pathlib import Path

import pandas as pd


INPUT_FILE = Path("03_business_rules_gravity/input_data/eco_conduite_alarmes_filter.csv")
OUTPUT_FILE = Path("03_business_rules_gravity/output_data/eco_conduite_alarmes_gravity.csv")
INPUT_FILE_NEXT_STEP = Path("04_analysis/input_data/eco_conduite_alarmes_gravity.csv")
FINAL_STEP_FILE = Path("05_courrel_generation/input_data/eco_conduite_alarmes_gravity.csv")

GRAVITY_MAP = {
    98: 1,
    105: 2,
    110: 3,
    115: 4,
    120: 5,
}


def assign_gravity() -> pd.DataFrame:
    df = pd.read_csv(INPUT_FILE)

    df["alarm_decode"] = pd.to_numeric(df["alarm_decode"], errors="coerce")
    df["gravity_score"] = df["alarm_decode"].map(GRAVITY_MAP)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False)
    df.to_csv(INPUT_FILE_NEXT_STEP, index=False)
    df.to_csv(FINAL_STEP_FILE, index=False)
    return df


if __name__ == "__main__":
    assign_gravity()
