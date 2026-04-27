from pathlib import Path

import pandas as pd


INPUT_FILE = Path("02_business_rules_filter/input_data/eco_conduite_alarmes_clean.csv")
OUTPUT_FILE = Path("02_business_rules_filter/output_data/eco_conduite_alarmes_filter.csv")
TECHNICAL_OUTPUT_FILE = Path("02_business_rules_filter/output_data/eco_conduite_alarmes_technical_controls.csv")
INPUT_FILE_NEXT_STEP = Path("03_business_rules_gravity/input_data/eco_conduite_alarmes_filter.csv")


def filter_data() -> pd.DataFrame:
    df = pd.read_csv(INPUT_FILE)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

    # Détection des rafales techniques : plus de 5 alarmes sur une fenêtre glissante de 2 secondes.
    # La détection se fait par conducteur pour repérer des comportements anormaux localisés.
    sorted_df = df.sort_values(["conducteur", "date"], ascending=[True, True]).copy()
    sorted_df["_ones"] = 1

    def mark_technical_controls(group: pd.DataFrame) -> pd.DataFrame:
        group = group.sort_values("date").copy()
        group["_technical_count"] = 0.0

        valid_dates = group["date"].notna()
        if valid_dates.any():
            counts = (
                group.loc[valid_dates]
                .set_index("date")["_ones"]
                .rolling("1s")
                .sum()
                .to_numpy()
            )
            group.loc[valid_dates, "_technical_count"] = counts

        return group

    sorted_df = sorted_df.groupby("conducteur", group_keys=False).apply(mark_technical_controls)
    if "conducteur" not in sorted_df.columns:
        sorted_df["conducteur"] = df.loc[sorted_df.index, "conducteur"].values
    technical_mask = sorted_df["_technical_count"] > 5

    technical_controls = sorted_df.loc[technical_mask].drop(columns=["_ones", "_technical_count"], errors="ignore").copy()
    df = sorted_df.loc[~technical_mask].drop(columns=["_ones", "_technical_count"], errors="ignore").copy()

    # On conserve uniquement les alertes de vitesse avec un score au moins égal à 98.
    df["alarm_decode"] = pd.to_numeric(df["alarm_decode"], errors="coerce")
    df = df[(df["alarm_type"] == "VITESSE") & (df["alarm_decode"] >= 98)].copy()

    # Si plusieurs alertes existent pour le même conducteur dans une fenêtre
    # glissante de 60 secondes, on garde celle avec le plus grand score.
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.sort_values(["date", "alarm_decode"], ascending=[True, False]).copy()

    kept_rows = []
    for _, group in df.groupby("conducteur", sort=False):
        group = group.sort_values(["date", "alarm_decode"], ascending=[True, False]).copy()

        current_cluster = 0
        cluster_ids = []
        previous_date = None
        for current_date in group["date"]:
            if previous_date is None or pd.isna(current_date) or pd.isna(previous_date):
                current_cluster += 1
            else:
                delta_seconds = (current_date - previous_date).total_seconds()
                if delta_seconds > 60:
                    current_cluster += 1
            cluster_ids.append(current_cluster)
            previous_date = current_date

        group["time_cluster"] = cluster_ids
        group = group.sort_values(
            ["time_cluster", "alarm_decode", "date"],
            ascending=[True, False, True],
        )
        group = group.drop_duplicates(subset=["time_cluster"], keep="first")
        kept_rows.append(group)

    if kept_rows:
        df = pd.concat(kept_rows, ignore_index=True)
    else:
        df = df.iloc[0:0].copy()

    df = df.drop(columns=["time_cluster"], errors="ignore")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    TECHNICAL_OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False)
    technical_controls.to_csv(TECHNICAL_OUTPUT_FILE, index=False)
    df.to_csv(INPUT_FILE_NEXT_STEP, index=False)
    return df


if __name__ == "__main__":
    filter_data()
