"""Gate d'équité : bloque un modèle plus inéquitable que la référence (extension).

Évalue le modèle ONNX réellement servi (packaging/model/) sur le jeu de test et
compare, pour chaque attribut sensible de dataset.yaml, le ratio d'acceptation
(taux d'acceptation du groupe le moins accepté / du groupe le plus accepté) à la
référence de governance/fairness_reference.json. Ni MLflow ni cluster : tourne en CI.

Usage (racine du repo) :
    uv run python -m governance.fairness_gate
Code de sortie : 0 = le modèle passe, 1 = le modèle est bloqué.
"""

import argparse
import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
import pandas as pd

from src.dataset_config import DatasetConfig, load_config

MODEL = Path("packaging/model/model.onnx")
METADATA = Path("packaging/model/metadata.json")
REFERENCE = Path("governance/fairness_reference.json")
TEST_DATA = Path("data/processed/test.csv")


def predict_refusals(cfg: DatasetConfig, model: Path, X: pd.DataFrame, threshold: float):
    """Décisions 0/1 (1 = refus) du modèle ONNX, avec les mêmes entrées que l'API."""
    session = ort.InferenceSession(str(model), providers=["CPUExecutionProvider"])
    feed = {c: X[[c]].to_numpy(dtype=np.float64) for c in cfg.numeric}
    feed |= {c: X[[c]].fillna("").to_numpy(dtype=object) for c in cfg.categorical}
    (proba,) = session.run(["probabilities"], feed)
    return (proba[:, 1] >= threshold).astype(int)


def acceptance_ratio(refused, groups: pd.Series, min_size: int) -> float | None:
    """Ratio d'acceptation min/max entre les groupes d'au moins ``min_size`` demandes.

    None s'il reste moins de deux groupes : aucune comparaison n'est possible.
    """
    accepted = pd.Series(1 - np.asarray(refused), index=groups.index)
    stats = accepted.groupby(groups).agg(["size", "mean"])
    rates = stats.loc[stats["size"] >= min_size, "mean"]
    if len(rates) < 2:
        return None
    # Tout le monde refusé dans tous les groupes : on ne laisse pas passer
    return float(rates.min() / rates.max()) if rates.max() > 0 else 0.0


def check(ratios: dict, reference: dict) -> list[str]:
    """Liste des raisons de blocage (vide : le modèle passe)."""
    failures = []
    for attribute, expected in reference["acceptance_ratio"].items():
        if expected is None:  # non évaluable dès la référence (groupe trop petit)
            continue
        current = ratios.get(attribute)
        floor = expected - reference["max_drop"]
        if current is None:
            failures.append(f"{attribute} : ratio non calculable (groupes trop petits)")
        elif current < floor:
            failures.append(f"{attribute} : ratio {current:.3f} < minimum {floor:.3f}")
    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Gate d'équité")
    parser.add_argument("--data", type=Path, default=TEST_DATA)
    parser.add_argument("--model", type=Path, default=MODEL)
    parser.add_argument("--metadata", type=Path, default=METADATA)
    parser.add_argument("--reference", type=Path, default=REFERENCE)
    parser.add_argument("--threshold", type=float, help="pour simuler un autre seuil")
    args = parser.parse_args(argv)

    cfg = load_config()
    reference = json.loads(args.reference.read_text(encoding="utf-8"))
    metadata = json.loads(args.metadata.read_text(encoding="utf-8"))
    threshold = args.threshold if args.threshold is not None else float(metadata["threshold"])

    X, _ = cfg.read_xy(args.data)
    refused = predict_refusals(cfg, args.model, X, threshold)
    groups = cfg.sensitive_frame(X)

    print(f"Modèle v{metadata.get('model_version')} · seuil {threshold:.4f} · {len(X)} demandes")
    ratios = {}
    for attribute, column in zip(cfg.sensitive, groups.columns, strict=True):
        ratio = acceptance_ratio(refused, groups[column], reference["min_group_size"])
        ratios[attribute.column] = ratio
        expected = reference["acceptance_ratio"].get(attribute.column)
        shown = "non évaluable" if ratio is None else f"{ratio:.3f}"
        ref = "-" if expected is None else f"{expected:.3f}"
        print(f"  {attribute.column:<16} ratio {shown:<14} référence {ref}")

    failures = check(ratios, reference)
    if failures:
        print("BLOQUÉ :")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print("OK : le modèle n'est pas plus inéquitable que la référence.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
