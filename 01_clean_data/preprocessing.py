from pathlib import Path

import pandas as pd


INPUT_FILE = Path("01_clean_data/input_data/eco_conduite_alarmes.csv")
OUTPUT_FILE = Path("01_clean_data/output_data/eco_conduite_alarmes_clean.csv")
INPUT_FILE_NEXT_STEP = Path("02_business_rules_filter/input_data/eco_conduite_alarmes_clean.csv")

def clean_data() -> pd.DataFrame:
    df = pd.read_csv(INPUT_FILE)

    # Suppression des lignes incomplètes sur les colonnes jugées essentielles.
    df = df.dropna(subset=["week", "alarm", "parc_code"])

    # Suppression des colonnes inutiles pour l'analyse finale.
    df = df.drop(columns=["processed_date"], errors="ignore")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False)
    df.to_csv(INPUT_FILE_NEXT_STEP, index=False)
    return df


if __name__ == "__main__":
    clean_data()
