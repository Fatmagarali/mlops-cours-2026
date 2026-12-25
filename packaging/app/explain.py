"""Explication d'une décision : effet de chaque variable sur le score du modèle servi.

Pour chaque variable, on compare le score de la demande à celui obtenu en remplaçant
cette variable par une valeur « de référence » tirée des données d'entraînement
(moyenne pour un nombre, chaque catégorie pondérée par sa fréquence sinon). La
différence est mesurée en log-cotes. Pour un modèle additif en log-cotes comme la
régression logistique, c'est exactement la valeur de Shapley de la variable ; pour un
autre modèle, ce n'en serait qu'une approximation.

Aucune dépendance de plus : seul le modèle ONNX est appelé, en un seul lot.
"""

from collections.abc import Callable
from typing import Any

import numpy as np

Score = Callable[[list[dict[str, Any]]], np.ndarray]


def logit(p) -> np.ndarray:
    p = np.clip(np.asarray(p, dtype=np.float64), 1e-7, 1 - 1e-7)
    return np.log(p / (1 - p))


def explain(score: Score, row: dict[str, Any], reference: dict) -> tuple[float, list[dict]]:
    """(probabilité, contributions triées de la plus forte à la plus faible).

    Contribution positive : la variable pousse vers la classe positive (le refus).
    """
    rows, slices = [row], {}
    for feature, mean in reference["numeric"].items():
        slices[feature] = (len(rows), np.array([1.0]))
        rows.append(row | {feature: mean})
    for feature, frequencies in reference["categorical"].items():
        weights = np.array(list(frequencies.values()), dtype=np.float64)
        slices[feature] = (len(rows), weights / weights.sum())
        rows += [row | {feature: value} for value in frequencies]

    proba = score(rows)
    logits = logit(proba)
    contributions = [
        {
            "feature": feature,
            "value": row[feature],
            "contribution": float(logits[0] - logits[start : start + len(weights)] @ weights),
        }
        for feature, (start, weights) in slices.items()
    ]
    contributions.sort(key=lambda c: abs(c["contribution"]), reverse=True)
    return float(proba[0]), contributions
