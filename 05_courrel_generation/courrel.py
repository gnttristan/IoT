from pathlib import Path

import pandas as pd


INPUT_DIR = Path("05_courrel_generation/input_data")
ALARM_FILE = INPUT_DIR / "eco_conduite_alarmes_gravity.csv"
SCORE_FILE = INPUT_DIR / "score_conducteurs.csv"
OUTPUT_DIR = Path("05_courrel_generation/output_data")


def build_letter(conducteur: str, infractions: int, infractions_details: list[str]) -> str:
    if infractions_details:
        displayed_details = infractions_details[:10]
        details_block = "\n".join(f"- {detail}" for detail in displayed_details)
        if len(infractions_details) > 10:
            details_block += "\n..."
    else:
        details_block = "- aucune infraction disponible"

    return (
        f"Objet : Courrier de rappel à l'ordre\n\n"
        f"Bonjour {conducteur},\n\n"
        f"Nos relevés montrent {infractions} infraction(s) liée(s) à la conduite.\n"
        f"Les infractions concernées sont :\n{details_block}\n\n"
        f"Nous vous invitons à redoubler de vigilance afin d'adopter une conduite plus sûre.\n\n"
        f"Cordialement,\n"
        f"L'équipe de suivi de conduite"
    )


def generate_courriers(
    alarm_file: Path = ALARM_FILE,
    score_file: Path = SCORE_FILE,
    output_dir: Path = OUTPUT_DIR,
) -> None:
    alarms = pd.read_csv(alarm_file)
    scores = pd.read_csv(score_file)

    alarms["date"] = pd.to_datetime(alarms["date"], errors="coerce")
    alarms["date_str"] = alarms["date"].dt.strftime("%d/%m/%Y %H:%M")
    alarms["infraction_label"] = (
        alarms["date_str"].fillna("date inconnue")
        + " - "
        + alarms["alarm"].fillna("infraction inconnue").astype(str)
    )

    risky_drivers = scores.loc[scores["is_risky"] == True, "conducteur"].dropna().astype(str)
    output_dir.mkdir(parents=True, exist_ok=True)

    for conducteur in risky_drivers[:1]:
        driver_alarms = alarms[alarms["conducteur"].astype(str) == conducteur].copy()
        infractions_details = (
            driver_alarms["infraction_label"].dropna().drop_duplicates().sort_values().tolist()
        )
        infractions = len(driver_alarms)
        letter = build_letter(
            conducteur=conducteur,
            infractions=infractions,
            infractions_details=infractions_details,
        )

        safe_name = conducteur.replace("/", "_").replace(" ", "_")
        (output_dir / f"{safe_name}.txt").write_text(letter, encoding="utf-8")


if __name__ == "__main__":
    generate_courriers()
