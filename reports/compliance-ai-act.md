# Rapport de conformité — AI Act et RGPD — `scoring-model` v11

Binôme : Fatma et Zeyneb Takrouni · Date : 24 décembre 2026 · Système : API de scoring de crédit,
InferenceService `scoring-model`, namespace `scoring` (KServe, cluster local kind)

## 1. Classification du risque

- **Usage pédagogique (actuel)** : prototype non mis sur le marché et non utilisé pour décider de
  crédits réels ; les obligations des systèmes à haut risque ne s'y appliquent pas.
- **Usage réel visé** (évaluer la solvabilité de personnes physiques) : système à **haut risque**,
  article 6(2) et **annexe III, point 5 b** du règlement (UE) 2024/1689 (la détection de fraude
  est exclue de ce point).
- **Échéance** : les obligations des systèmes à haut risque de l'annexe III s'appliquent à partir
  du **2 décembre 2027**, au lieu du 2 août 2026, depuis le règlement (UE) 2026/1744 (publié le
  24 juillet 2026, en vigueur le 27 juillet 2026).
- **Déjà applicable** : le RGPD, dès qu'il y a des données de personnes réelles, notamment
  l'article 22 (décision automatisée) et l'article 35 (analyse d'impact).

## 2. Checklist AI Act

| Obligation (système à haut risque) | Comment le projet y répond | Preuve |
|---|---|---|
| Gestion des risques (art. 9) | **Partiel** : seuil de promotion (ROC AUC ≥ 0,70), garde-fous canary, retour arrière. Pas de registre des risques. | `dataset.yaml`, `reports/rapport-m7.md` |
| Données et gouvernance (art. 10) | **Partiel** : données versionnées, analyse d'équité. Données de 1973-1975, non représentatives. | DVC, `reports/fairness_baseline.json` |
| Documentation technique (art. 11) | **Partiel** : Model Card et traçabilité du run. Ne couvre pas toute l'annexe IV. | `model-card/model-card.md`, MLflow |
| Journalisation (art. 12) | **Partiel** : métriques et journaux techniques. Conservation d'un journal par décision non démontrée. | Prometheus, Loki (Lab 7) |
| Transparence (art. 13) | **Partiel** : usages interdits, limites, explications locales. Pas de notice pour un déployeur. | Model Card, `reports/explanations_local.md` |
| Contrôle humain (art. 14) | **Non couvert** : aucune revue humaine ni procédure d'annulation d'une décision. | Aucune |
| Exactitude, robustesse, cybersécurité (art. 15) | **Partiel** : métriques, surveillance de la dérive, image durcie, scans, RBAC, secrets gérés. Pas de test adversarial. | Rapports Trivy et ModelScan, `k8s/` |

## 3. Preuves produites

| Fichier | Ce qu'il montre |
|---|---|
| `reports/trivy_full.txt`, `trivy_critical.txt` | État de l'image initiale (67 HIGH, 0 CRITICAL) |
| `reports/trivy_distroless.txt` | Image durcie : 21 HIGH, 0 CRITICAL (non déployée) |
| `reports/modelscan_pickle.txt` / `.json`, `modelscan_onnx.txt` | Pickle piégé détecté ; ONNX sans alerte |
| `reports/fairness_baseline.json` | Ratios d'acceptation sous 0,8 pour les trois attributs sensibles |
| `reports/fairness_mitigated.json` | Coût et effet de chaque stratégie d'atténuation |
| `reports/shap_*`, `reports/explanations_local.md` | Variables influentes et motifs par demande |
| `model-card/model-card.md` | Usage, limites, métriques, décisions |
| `k8s/rbac-scoring.yaml` | Identité minimale de l'API |
| `k8s/mlflow-creds-source.yaml` | Distribution des secrets sans valeur dans Git |

## 4. Écarts identifiés

- **Non prouvable automatiquement** : contrôle humain effectif, comité d'éthique, conservation de
  la documentation pendant 10 ans (art. 18), conservation des journaux au moins six mois,
  analyses d'impact.
- **Équité** : ratios d'acceptation de 0,698 (`age`), 0,611 (`personal_status`) et 0,611
  (`foreign_worker`) ; attributs sensibles utilisés par le modèle ; aucune atténuation déployée.
- **Données** : anciennes, petit jeu de test (200), groupes de 6 à 12 personnes non concluants.
- **Métriques** : écart non expliqué entre le run d'entraînement (coût 108) et l'audit local
  (coût 105).
- **Sécurité** : la production n'utilise pas encore l'image durcie ; `setuptools` 70.3.0
  (CVE-2025-47273) reste dans cette image.

## 5. Recommandations

Avant tout usage réel à haut risque :

1. Analyse d'impact relative à la protection des données (RGPD art. 35).
2. Analyse d'impact sur les droits fondamentaux (AI Act art. 27), requise des déployeurs d'un
   système d'évaluation de la solvabilité.
3. Enregistrement du système dans la base de données de l'UE (art. 49).
4. Revue humaine des refus et des cas proches du seuil, avec droit de contestation.
5. Explication compréhensible remise à la personne concernée.
6. Données récentes et représentatives, puis traitement des écarts d'équité.
7. Journal des décisions horodaté, avec version du modèle, et durée de conservation définie.
8. Déploiement de l'image durcie, correction de `setuptools`, audit annuel.

## Sources

- Règlement (UE) 2024/1689 (AI Act) : https://eur-lex.europa.eu/eli/reg/2024/1689/oj
- Règlement (UE) 2026/1744 (report des échéances) : https://eur-lex.europa.eu/eli/reg/2026/1744/oj
- Synthèse du report, cabinet Orrick :
  https://www.orrick.com/en/Insights/2026/07/EU-AI-Act-Update-Digital-Omnibus-Finalizes-8-Compliance-Changes
- Règlement (UE) 2016/679 (RGPD) : https://eur-lex.europa.eu/eli/reg/2016/679/oj
- CJUE, C-634/21, SCHUFA Holding, 7 décembre 2023 :
  https://curia.europa.eu/juris/liste.jsf?num=C-634/21
- CJUE, C-203/22, Dun & Bradstreet Austria, 27 février 2025 :
  https://curia.europa.eu/juris/liste.jsf?num=C-203/22
