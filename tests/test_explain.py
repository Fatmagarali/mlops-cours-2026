"""Tests de l'explication : calcul exact sur un modèle additif, puis routes de l'API."""

import sys

import numpy as np
import pytest
from app.explain import explain

from pipelines.gitops import payload

REFERENCE = {"numeric": {"x": 2.0}, "categorical": {"c": {"a": 0.75, "b": 0.25}}}


def additive(rows):
    """Modèle logistique jouet : logit = 0,5·x + (2 si c vaut « b »)."""
    z = np.array([0.5 * r["x"] + 2.0 * (r["c"] == "b") for r in rows])
    return 1 / (1 + np.exp(-z))


def test_contributions_exactes_sur_un_modele_logistique():
    _, contributions = explain(additive, {"x": 6.0, "c": "b"}, REFERENCE)
    values = {c["feature"]: c["contribution"] for c in contributions}
    assert values["x"] == pytest.approx(0.5 * (6 - 2))
    assert values["c"] == pytest.approx(2.0 * (1 - 0.25))
    assert contributions[0]["feature"] == "x"  # la plus forte d'abord


def test_route_explain(api, contract, monkeypatch):
    serve = sys.modules["app.serve"]
    row = payload()["instances"][0]
    reference = {
        "numeric": {c: 1.0 for c in contract.numeric},
        "categorical": {c: {str(row[c]): 1.0} for c in contract.categorical},
    }
    monkeypatch.setattr(serve, "reference", reference)
    body = api.post("/explain", json={"instance": row}).json()
    predicted = api.post("/predict", json={"instances": [row]}).json()["predictions"][0]
    assert body["probability"] == pytest.approx(predicted["probability"])
    assert body["prediction"] == predicted["prediction"]
    assert {c["feature"] for c in body["contributions"]} == set(contract.features)


def test_explain_sans_reference(api, monkeypatch):
    monkeypatch.setattr(sys.modules["app.serve"], "reference", None)
    row = payload()["instances"][0]
    assert api.post("/explain", json={"instance": row}).status_code == 503


def test_page_web(api):
    r = api.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
