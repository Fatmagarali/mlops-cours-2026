# Analyse du canary

- Date : 2026-12-24T12:07:28+00:00 · fenêtre `5m` · ISVC `scoring-model` (namespace `scoring`)
- Trafic canary : 10 %
- **Décision : CONTINUE** → `uv run python -m pipelines.gitops canary 50`

| Mesure | Stable | Canary |
|---|---|---|
| Révision | `scoring-model-predictor-00007` | `scoring-model-predictor-00008` |
| model_version | 11 | 11 |
| api_version | 2.1.12 | 2.1.13 |
| threshold | 0.3182 | 0.3182 |
| requests | 8552 | 837 |
| predictions | 8552 | 837 |
| error_rate | 0.000 | 0.000 |
| p95_ms | 4.800 | 4.700 |
| positive_rate | 0.589 | 0.596 |
| mean_score | 0.415 | 0.423 |

| Garde-fou | Statut | Détail |
|---|---|---|
| observabilité | PASS | métriques du canary scrapées (up=1) |
| volume | PASS | stable 8552 / canary 837 requêtes /predict (minimum 100) |
| erreurs | PASS | 5xx canary 0.00% (stable 0.00%, max 1.00%) |
| latence | PASS | P95 canary 4.7 ms (stable 4.8 ms, max 30 ms) |
| scores | PASS | PSI des scores canary/stable 0.018 (max 0.25) |
| décisions | PASS | taux de décision positive canary 59.6% vs stable 58.9% (écart +0.7%, max ±10%) |

Requêtes PromQL :

- requests : `sum by (revision) (increase(http_requests_total{namespace="scoring",isvc="scoring-model",handler="/predict"}[5m]))`
- errors : `sum by (revision) (increase(http_requests_total{namespace="scoring",isvc="scoring-model",handler="/predict",code=~"5.."}[5m]))`
- predictions : `sum by (revision) (increase(ml_predictions_total{namespace="scoring",isvc="scoring-model"}[5m]))`
- positives : `sum by (revision) (increase(ml_predictions_total{namespace="scoring",isvc="scoring-model",outcome="1"}[5m]))`
- score_sum : `sum by (revision) (increase(ml_prediction_score_sum{namespace="scoring",isvc="scoring-model"}[5m]))`
- p95_seconds : `histogram_quantile(0.95, sum by (revision, le) (rate(ml_inference_latency_seconds_bucket{namespace="scoring",isvc="scoring-model"}[5m])))`
- score_buckets : `sum by (revision, le) (increase(ml_prediction_score_bucket{namespace="scoring",isvc="scoring-model"}[5m]))`
- model_info : `max by (revision, model_version, api_version, threshold) (ml_model_info{namespace="scoring",isvc="scoring-model"})`
- up : `max by (revision) (up{namespace="scoring",isvc="scoring-model"})`
