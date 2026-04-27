from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


INPUT_FILE = Path("04_analysis/input_data/eco_conduite_alarmes_gravity.csv")
OUTPUT_DIR = Path("04_analysis/output_data")
NEXT_STEP_INPUT_DIR = Path("05_courrel_generation/input_data")


def load_data(input_file: Path = INPUT_FILE) -> pd.DataFrame:
    df = pd.read_csv(input_file)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["gravity_score"] = pd.to_numeric(df["gravity_score"], errors="coerce").astype("Int64")
    return df


def add_day_night(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    hour = df["date"].dt.hour
    df["period"] = "nuit"
    df.loc[hour.between(6, 18, inclusive="both"), "period"] = "jour"
    return df


def build_driver_risk_scores(df: pd.DataFrame) -> pd.DataFrame:
    driver_scores = (
        df.assign(temp_score=df["gravity_score"].apply(lambda value: 1 if value == 1 else 3))
        .groupby("conducteur", as_index=False)["temp_score"]
        .sum()
        .rename(columns={"temp_score": "risk_score"})
    )
    driver_scores["is_risky"] = driver_scores["risk_score"] >= 3
    return driver_scores.sort_values(["risk_score", "conducteur"], ascending=[False, True])


def save_plot(fig: plt.Figure, filename: str) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTPUT_DIR / filename, bbox_inches="tight", dpi=150)
    plt.close(fig)


def plot_overrides_by_period(df: pd.DataFrame) -> None:
    counts = (
        df.groupby(["period", "gravity_score"])
        .size()
        .reset_index(name="count")
        .pivot(index="period", columns="gravity_score", values="count")
        .fillna(0)
        .reindex(["jour", "nuit"])
    )

    fig, ax = plt.subplots(figsize=(8, 5))
    counts.plot(kind="bar", ax=ax)
    ax.set_title("Dépassements selon jour / nuit")
    ax.set_xlabel("Période")
    ax.set_ylabel("Nombre d'alertes")
    ax.legend(title="Gravité")
    ax.tick_params(axis="x", rotation=0)
    save_plot(fig, "01_depassements_jour_nuit.png")


def plot_alerts_by_week_and_gravity(df: pd.DataFrame) -> None:
    counts = (
        df.groupby(["week", "gravity_score"])
        .size()
        .reset_index(name="count")
        .pivot(index="week", columns="gravity_score", values="count")
        .fillna(0)
        .sort_index()
    )

    fig, ax = plt.subplots(figsize=(10, 5))
    counts.plot(kind="bar", ax=ax)
    ax.set_title("Nombre d'alertes par semaine et gravité")
    ax.set_xlabel("Semaine")
    ax.set_ylabel("Nombre d'alertes")
    ax.legend(title="Gravité")
    ax.tick_params(axis="x", rotation=0)
    save_plot(fig, "02_alertes_par_semaine_et_gravite.png")


def plot_risky_drivers_by_week(df: pd.DataFrame, driver_scores: pd.DataFrame) -> None:
    risky_drivers = set(driver_scores.loc[driver_scores["is_risky"], "conducteur"])
    risky_by_week = (
        df[df["conducteur"].isin(risky_drivers)]
        .groupby("week")["conducteur"]
        .nunique()
        .sort_index()
    )

    fig, ax = plt.subplots(figsize=(10, 5))
    risky_by_week.plot(kind="bar", ax=ax, color="#F58518")
    ax.set_title("Nombre de conducteurs à risque par semaine")
    ax.set_xlabel("Semaine")
    ax.set_ylabel("Nombre de conducteurs")
    ax.tick_params(axis="x", rotation=0)
    save_plot(fig, "03_conducteurs_a_risque_par_semaine.png")


def export_tables(df: pd.DataFrame, driver_scores: pd.DataFrame) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df.to_csv(OUTPUT_DIR / "eco_conduite_alarmes_gravity_analyse.csv", index=False)
    driver_scores.to_csv(OUTPUT_DIR / "score_conducteurs.csv", index=False)
    driver_scores.to_csv(NEXT_STEP_INPUT_DIR / "score_conducteurs.csv", index=False)
    driver_scores.loc[driver_scores["is_risky"], ["conducteur"]].drop_duplicates().to_csv(
        OUTPUT_DIR / "conducteurs_a_risque.csv",
        index=False,
    )


def main() -> None:
    df = load_data()
    df = add_day_night(df)
    driver_scores = build_driver_risk_scores(df)

    export_tables(df, driver_scores)
    plot_overrides_by_period(df)
    plot_alerts_by_week_and_gravity(df)
    plot_risky_drivers_by_week(df, driver_scores)


if __name__ == "__main__":
    main()
