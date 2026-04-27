# IoT Projet

## Étape 1 : Découverte des données

### Colonnes de `eco_conduite_alarmes.csv`

- `id` : numéro unique de chaque alarme. Type : entier.
- `alarm_type` : famille de l'alerte, par exemple freinage ou accélération. Type : texte.
- `materiel` : véhicule ou équipement concerné. Type : texte.
- `immatriculation` : plaque d'immatriculation du véhicule. Type : texte.
- `conducteur` : identifiant de la personne qui conduisait. Type : texte.
- `date` : date et heure exactes de l'alerte. Type : date/heure.
- `week` : numéro de la semaine dans l'année. Type : entier.
- `alarm` : description courte de l'alerte. Type : texte.
- `parc_code` : code qui identifie le véhicule ou le parc. Type : texte.
- `alarm_decode` : explication plus détaillée de l'alerte. Type : texte.
- `processed_date` : date à laquelle la donnée a été traitée. Type : date/heure.

### Liste d’observations

- `week`, `alarm` et `parc_code` possèdent une valeur nulle (la même). Ces colonnes semblent importantes
alors la ligne correspondante sera filtrée du jeu de données.
- `processed_date` possède uniquement des valeurs nulles : cette colonne semble inutile et sera supprimée.
- `alarm_decode` est présent uniquement pour les alertes de dépassement de vitesse, mais l'information est déjà présente dans
`alarm`. On supprime également cette colonne pour uniformiser les données, peu importe le type d'alarme.

## Étape 2 : Compréhension du besoin métier
Il y a deux types d'alarmes :
- Excès de vitesse
- Freinage brusque

Les alarmes de freinage brusque ne sont pas à prendre en compte.

Définition d'un excès de vitesse :
La règle métier stipule qu'un conducteur est réellement en excès de vitesse s'il est à plus de 98 km/h.
Les lignes de données qui vont nous intéresser sont donc seulement celles qui :
- concernent les excès de vitesses
- dont la vitesse dépasse 98 km/h

Un excès de vitesse important (120 km/h par exemple) possède plusieurs alertes de vitesse car elle a été déclenchée
pour 98 / 105 / 115 / 120 : on ne garde que l'alarme la plus importante par minute.

## Étape 3 : Traitement des données

### Rappel de la liste d’observations

- `week`, `alarm` et `parc_code` possèdent une valeur nulle (la même). Ces colonnes semblent importantes
alors la ligne correspondante sera filtrée du jeu de données.
- `processed_date` possède uniquement des valeurs nulles : cette colonne semble inutile et sera supprimée.
- `alarm_decode` est présent uniquement pour les alertes de dépassement de vitesse, mais l'information est déjà présente dans
`alarm`. On supprime également cette colonne pour uniformiser les données, peu importe le type d'alarme.

### Code et logique du nettoyage :

Le nettoyage est défini dans [01_clean_data/preprocessing.py](01_clean_data/preprocessing.py).

```python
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
```

### Code et logique du filtrage par règles métiers :

Rappelons les règles métiers, nous nous intéressons aux :
- excès de vitesses
- dont la vitesse dépasse 98 km/h

Un excès de vitesse important (120 km/h par exemple) possède plusieurs alertes de vitesse car elle a été déclenchée
pour 98 / 105 / 115 / 120 : on ne garde que l'alarme la plus importante par minute.

Le filtrage de la donnée est défini dans [02_business_rules_filter/filter.py](02_business_rules_filter/filter.py).

```python
from pathlib import Path

import pandas as pd


INPUT_FILE = Path("02_business_rules_filter/input_data/eco_conduite_alarmes_clean.csv")
OUTPUT_FILE = Path("02_business_rules_filter/output_data/eco_conduite_alarmes_filter.csv")
INPUT_FILE_NEXT_STEP = Path("03_business_rules_gravity/input_data/eco_conduite_alarmes_filter.csv")


def filter_data() -> pd.DataFrame:
    df = pd.read_csv(INPUT_FILE)

    # On conserve uniquement les alertes de vitesse avec un score au moins égal à 98.
    df["alarm_decode"] = pd.to_numeric(df["alarm_decode"], errors="coerce")
    df = df[(df["alarm_type"] == "VITESSE") & (df["alarm_decode"] >= 98)].copy()

    # Si plusieurs alertes existent pour la même immatriculation à la même minute,
    # on garde celle avec le plus grand score.
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["minute"] = df["date"].dt.floor("min")
    df = df.sort_values(["immatriculation", "minute", "alarm_decode"], ascending=[True, True, False])
    df = df.drop_duplicates(subset=["immatriculation", "minute"], keep="first")
    df = df.drop(columns=["minute"])

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False)
    df.to_csv(INPUT_FILE_NEXT_STEP, index=False)
    return df


if __name__ == "__main__":
    filter_data()
```

### Gravité des dépassements :
La gravité des dépassements est définie par :
- 98 km/h : 1 (faible)
- 105 km/h : 2 (modéré)
- 110 km/h : 2 (important)
- 115 km/h : 3 (très important)
- 120 km/h : 4 (extrême)


## Étape 4 : Analyse
Le scoring par conducteurs est normalement attendu à l'étape 5, mais il est plus cohérent de le faire ici pour
identifier les conducteurs à risque en tenant compte de la gravité des infractions.

La logique :
- créer une colonne : `temp_score` qui vaut 1 quand `gravity_score = 1`, sinon 3
- sommer les scores `temp_score` pour chaque conducteur
- Définir un conducteur à risque si son score d'alerte est >= 3
- Générer les visualisations suivantes : (gravity_score et pas temp_score)
  - Dépassements selon jour/nuit, avec une barre pour chaque gravité d’alerte
  - Nombre d’alertes par gravité d’alertes par semaine
  - Score des alertes
  - Nombre de conducteurs à risque par semaine
Sachant que la semaine commence le dimanche.

Il faut également prendre en compte les véhicules qui déclenchent un nombre absurde d'alertes très rapidement. Il s'agit
de contrôles techniques pour lequels la carte du conducteur n'a pas été enlevée (oubli).
La règle de filtrage est : les véhicules dont 5 alertes ont été déclenchées en moins d'une secondes.

C'est implémenté dans [03_business_rules_gravity/filter.py](03_business_rules_gravity/filter.py).
Le code correspondant est le suivant :
```python
    def mark_technical_controls(group: pd.DataFrame) -> pd.DataFrame:
        group = group.sort_values("date").copy()
        group["_technical_count"] = 0.0

        valid_dates = group["date"].notna()
        if valid_dates.any():
            counts = (
                group.loc[valid_dates]
                .set_index("date")["_ones"]
                .rolling("2s")
                .sum()
                .to_numpy()
            )
            group.loc[valid_dates, "_technical_count"] = counts

        return group
```

Il en résulte les résultats suivants :

Le conducteur 1000 est concerné.

| id | alarm_type | immatriculation | date | alarm_decode | conducteur |
| --- | --- | --- | --- | ---: | --- |
| 4766434 | VITESSE | IQ-609-OT | 2026-01-02 11:21:30 | 98.0 | CONDUCTEUR-1000 |
| 4766435 | VITESSE | IQ-609-OT | 2026-01-02 11:21:30 | 70.0 | CONDUCTEUR-1000 |
| 4766436 | VITESSE | IQ-609-OT | 2026-01-02 11:21:30 | 75.0 | CONDUCTEUR-1000 |
| 4766437 | VITESSE | IQ-609-OT | 2026-01-02 11:21:30 | 80.0 | CONDUCTEUR-1000 |
| 5461522 | VITESSE | XJ-168-LG | 2026-01-21 13:30:31 | 98.0 | CONDUCTEUR-1000 |

La logique est implémentée dans [04_analysis/analysis.py](04_analysis/analysis.py).
(pas de code ici car trop long)

Il en résulte les tableaux suivants, avec un aperçu des premières lignes :

**Score d'alerte des conducteurs**

| conducteur | risk_score | is_risky |
| --- | ---: | --- |
| CONDUCTEUR-7267 | 373 | True |
| CONDUCTEUR-8251 | 136 | True |
| CONDUCTEUR-6642 | 122 | True |
| CONDUCTEUR-5088 | 93 | True |
| CONDUCTEUR-4967 | 85 | True |
| CONDUCTEUR-6604 | 85 | True |
| CONDUCTEUR-7286 | 77 | True |
| CONDUCTEUR-5072 | 64 | True |
| CONDUCTEUR-4545 | 57 | True |

**Conducteurs à risque**

| conducteur |
| --- |
| CONDUCTEUR-7267 |
| CONDUCTEUR-8251 |
| CONDUCTEUR-6642 |
| CONDUCTEUR-5088 |
| CONDUCTEUR-4967 |
| CONDUCTEUR-6604 |
| CONDUCTEUR-7286 |
| CONDUCTEUR-5072 |
| CONDUCTEUR-4545 |

ainsi que les schémas suivants :
- Dépassements selon jour/nuit :
![depassements_selon_jour_nuit](04_analysis/output_data/01_depassements_jour_nuit.png)

- Alertes par semaine / gravité :
![alertes_par_semaine_gravite](04_analysis/output_data/02_alertes_par_semaine_et_gravite.png)

- Nombre de conducteurs à risque par semaine :
![conducteurs_a_risque_par_semaine](04_analysis/output_data/03_conducteurs_a_risque_par_semaine.png)


## Étape 5 : Aide à la décision

Un courrier est déclenché quand un conducteur dépasse le score `temp_score` de 3, ce qui signifie qu'il a soit :
- Dépassé 98 km/h 3 fois
- Dépassé n'importe quel seuil de vitesse supérieur au moins une fois


## Étape 6 : Génération de courrier

La génération de courrier est faite dans [05_courrel_generation/courrel.py](05_courrel_generation/courrel.py).

Le script :
- lit [05_courrel_generation/input_data/eco_conduite_alarmes_gravity.csv](05_courrel_generation/input_data/eco_conduite_alarmes_gravity.csv)
- lit [05_courrel_generation/input_data/score_conducteurs.csv](05_courrel_generation/input_data/score_conducteurs.csv)
- conserve seulement les conducteurs marqués `is_risky`
- génère un courrier personnalisé pour chacun d'eux

Les données injectées automatiquement sont :
- le nom du conducteur
- le nombre total d'infractions
- la liste des infractions sous forme `date - alarm`

Le courrier affiche au maximum 10 infractions.
Si un conducteur en a plus, la liste est tronquée avec `...`.

Chaque courrier est exporté dans [05_courrel_generation/output_data](05_courrel_generation/output_data) au format `.txt`, avec un fichier par conducteur.
