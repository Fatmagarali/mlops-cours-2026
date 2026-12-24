# Rapport — Lab 7 : monitoring du modèle de scoring

## 1. Architecture déployée

```
 traffic.py ──> Kourier :30080 ──> InferenceService scoring-model (KServe / Knative)
                                   révision stable + révision canary
                                   FastAPI : /predict, /metrics, journal JSON
                                        │                      │
                             PodMonitor │                      │ stdout
                                        v                      v
 CronJob scoring-drift ──> Pushgateway ──> Prometheus       Alloy ──> Loki
 (Evidently, toutes les 15 min)               │   │                     │
                                              │   └────> Grafana <──────┘
                                              v
                                        Alertmanager ──> webhook.site (à la place de Slack)

 job de drift ──> webhook CT (Lab 6, :8095) ──> pipeline KFP de ré-entraînement
 pipelines.gitops ──> Git (main) ──> Argo CD ──> cluster kind mlops-lab
```

## 2. Instrumentation et dashboard

| Métrique | Type | Labels | Question à laquelle elle répond |
|---|---|---|---|
| `http_requests_total` | Counter | method, handler, code | Combien de requêtes, et quelle part en erreur ? |
| `ml_inference_latency_seconds` | Histogram | aucun | Les réponses sont-elles assez rapides (P95, P99) ? |
| `ml_predictions_total` | Counter | model, version, outcome | Quelle part de refus (outcome=1) ? |
| `ml_prediction_score` | Histogram | aucun | La distribution des scores change-t-elle ? |
| `ml_predictions_by_group_total` | Counter | attribute, group, outcome | Les décisions diffèrent-elles selon un attribut sensible ? |
| `ml_model` | Info | model, model_version, etc. | Quelle version est servie ? |

Le job de drift publie aussi `ml_drift_score`, `ml_drift_detected`, `ml_drift_share`,
`ml_drift_threshold` et `ml_drift_current_rows` dans le Pushgateway.

Trafic normal :

![Dashboard, trafic normal](m7/dashboard-trafic-normal.png)

Sur une heure, avec l'épisode de drift (vers 12:40-12:55) puis le canary :

![Dashboard, drift et canary](m7/dashboard-drift-canary.png)

## 3. Alertes

| Alerte | Condition (PromQL, namespace `scoring`) | Sévérité | Runbook (`monitoring/runbooks.md`) |
|---|---|---|---|
| ScoringHighLatency | `scoring:latency_p95:5m > 0.2` pendant 5 min | warning | `#scoringhighlatency` |
| ScoringErrorBudgetBurn | taux de 5xx > 14,4 × 0,005 (1 h et 5 min) ou > 6 × 0,005 (6 h et 30 min), pendant 2 min | critical | `#scoringerrorbudgetburn` |
| ScoringDataDrift | `(ml_drift_detected == 1) * on (model) group_left () ml_drift_share` pendant 5 min | warning | `#scoringdatadrift` |
| ScoringPositiveRateShift | écart de refus entre 5 min et 6 h > 0,10, avec du trafic, pendant 5 min | warning | `#scoringpositiverateshift` |
| ScoringNoReplicaAvailable | moins d'un réplica disponible pendant 2 min | critical | `#scoringnoreplicaavailable` |
| ScoringDriftJobStale | aucune publication du job de drift depuis plus de 45 min, pendant 5 min | warning | `#scoringdriftjobstale` |

**Pourquoi un burn rate plutôt qu'un seuil brut ?** Le SLO est de 99,5 % de requêtes sans 5xx,
soit un budget d'erreur de 0,5 %. Le burn rate mesure à quelle vitesse ce budget est consommé.
La fenêtre longue évite d'alerter sur un pic isolé, la fenêtre courte vérifie que le problème
est toujours en cours. Un incident grave est ainsi signalé vite, une dégradation lente aussi.

## 4. Démo drift → alerte → ré-entraînement

Dérive injectée : `age=0.6`, `credit_amount=2.5`. Date : 24/12/2026, heure de Tunis.

| Horodatage | Événement |
|---|---|
| 12:39 | alerte de test `ScoringTestSlack` reçue sur webhook.site (route de notification vérifiée) |
| 12:40 | début du trafic dérivé |
| 12:44 | job de drift `manual-run-2` : 2 variables sur 20 en dérive, PSI `age` = 2,784, `credit_amount` = 1,045 (seuil 0,25) |
| 12:45 | alerte ScoringDataDrift en Pending |
| 12:46 | `calc_drift.py` lancé en local (PSI `age` = 4,165, `credit_amount` = 1,441) : webhook CT en HTTP 202, run KFP `ct-evidently-drift-20261224-124622` (run_id `6cba48e6-da4c-4aac-b68f-c2bae075154b`) |
| 12:51 | alerte ScoringDataDrift observée en Firing (2) |

Le ré-entraînement a été déclenché par le lancement local du job de drift, avant le passage
de l'alerte en Firing.

![Alerte ScoringDataDrift en Firing](m7/alerte-drift-firing.png)

![Run KFP de ré-entraînement](m7/kfp-run-reentrainement.png)

**Résultats.** Le taux de refus est passé de 58,5 % (score moyen 0,413) à 67,5 % (0,484),
sans requête en erreur. L'écart de 9 points reste sous le seuil de 10 points :
ScoringPositiveRateShift ne s'est pas déclenchée. Le run KFP a réussi (SUCCEEDED), mais le
modèle candidat n'a pas été promu (`@champion` : None) : aucun canary n'a été poussé.

## 5. Analyse du canary

Révision stable `00007` (image 2.1.12), canary `00008` (image 2.1.13), modèle v11.
Fenêtre d'analyse : 5 minutes.

| Garde-fou | Canary à 10 % | Canary à 50 % | Seuil |
|---|---|---|---|
| Observabilité (up) | PASS (1) | PASS (1) | up = 1 |
| Volume stable / canary | PASS 8697 / 944 | PASS 4666 / 3656 | au moins 100 |
| Erreurs 5xx canary | PASS 0,00 % | PASS 0,00 % | 1 % max |
| Latence P95 canary / stable | PASS 4,8 / 4,8 ms | PASS 4,8 / 4,8 ms | 30 ms max |
| PSI des scores | PASS 0,019 | PASS 0,017 | 0,25 max |
| Refus canary / stable | PASS 59,0 / 58,7 % | PASS 59,3 / 58,4 % | écart de 10 points max |
| Décision | CONTINUE (50 %) | PROMOTE (100 %) | |

Commande appliquée à chaque palier : `python monitoring/canary_analysis.py --apply --push`.

**Démo de rollback.** Image `2.0.0` (modèle v9) déployée à 10 % (révision `00009`).
Résultat : `[FAIL] observabilité canary non scrapé (up=0)`, décision ROLLBACK appliquée
automatiquement. L'alias `@champion` (v11) est resté inchangé.

**État final.** Après `pipelines.gitops deploy --env prod --canary 100 --push` :
`scoring-model` prêt, LATEST = 100, révision `00010`, image 2.1.13, modèle v11.

## 6. Améliorations à prévoir

1. Déclencher le ré-entraînement depuis Alertmanager (label `ct_trigger`), après vérification
   que le drift persiste, au lieu d'un lancement manuel.
2. Collecter les labels réels, connus avec retard, pour mesurer la performance du modèle et
   pas seulement la dérive des données.
3. Ajuster le seuil de ScoringPositiveRateShift : un écart de 9 points n'a pas été signalé.
4. Exporter la raison du refus de promotion d'un modèle candidat et la notifier.
5. Remplacer webhook.site par un canal d'équipe et définir la rétention des journaux Loki.

## Remarque sur `make check-m7` (14/15)

La vérification « Dashboard scoring-overview chargé par Grafana » échoue à cause du script :
il exécute `test -f` dans le conteneur `grafana`, où cette commande n'existe pas
(`exec: "test": executable file not found`). Le dashboard est bien chargé :
`ls /tmp/dashboards` depuis le conteneur `grafana-sc-dashboard` liste
`scoring-overview.json`, et l'API de Grafana (`/api/search`) le retourne.
