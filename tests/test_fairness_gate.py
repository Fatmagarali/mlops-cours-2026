"""Tests du gate d'équité : un cas qui passe, des cas qui bloquent (sans données DVC)."""

import pandas as pd

from governance.fairness_gate import acceptance_ratio, check

REFERENCE = {"max_drop": 0.05, "acceptance_ratio": {"age": 0.70, "foreign_worker": None}}


def decisions(refused_young: int, refused_old: int):
    """100 jeunes et 100 plus âgés, avec un nombre de refus choisi dans chaque groupe."""
    refused = [1] * refused_young + [0] * (100 - refused_young)
    refused += [1] * refused_old + [0] * (100 - refused_old)
    return refused, pd.Series(["<25"] * 100 + [">=25"] * 100)


def test_ratio_d_acceptation():
    refused, groups = decisions(65, 50)  # acceptés : 35 % contre 50 %
    assert acceptance_ratio(refused, groups, 30) == 0.7


def test_modele_equivalent_passe():
    assert check({"age": 0.68}, REFERENCE) == []


def test_modele_plus_inequitable_bloque():
    refused, groups = decisions(80, 50)  # ratio 0,40
    failures = check({"age": acceptance_ratio(refused, groups, 30)}, REFERENCE)
    assert len(failures) == 1
    assert failures[0].startswith("age")


def test_petits_groupes_ignores():
    groups = pd.Series(["a"] * 50 + ["b"] * 6)
    assert acceptance_ratio([0] * 56, groups, 30) is None


def test_tout_refuser_est_bloque():
    refused, groups = decisions(100, 100)
    assert acceptance_ratio(refused, groups, 30) == 0.0


def test_ratio_devenu_incalculable_bloque():
    assert check({"age": None}, REFERENCE) != []
