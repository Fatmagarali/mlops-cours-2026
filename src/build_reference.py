"""Valeurs de référence des explications, calculées sur le jeu d'entraînement.

Seules des statistiques agrégées sont écrites (moyennes et fréquences), aucune demande.

Usage (racine du repo) :
    uv run python -m src.build_reference
"""

import json
from pathlib import Path

from src.dataset_config import load_config

TRAIN_CSV = Path("data/processed/train.csv")
OUTPUT = Path("packaging/model/reference.json")


def main() -> None:
    cfg = load_config()
    X, _ = cfg.read_xy(TRAIN_CSV)
    reference = {
        "rows": len(X),
        "numeric": {c: round(float(X[c].mean()), 4) for c in cfg.numeric},
        "categorical": {
            c: {str(k): round(float(v), 6) for k, v in X[c].value_counts(normalize=True).items()}
            for c in cfg.categorical
        },
    }
    OUTPUT.write_text(json.dumps(reference, indent=2, ensure_ascii=False) + "\n")
    print(f"{len(X)} demandes -> {OUTPUT}")


if __name__ == "__main__":
    main()
