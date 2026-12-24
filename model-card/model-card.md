# Model Card — `scoring-model` v11 (probabilité de défaut pour une demande de crédit à la consommation)

Binôme : Fatma et Zeyneb Takrouni · Dataset : `german-credit` · Date : 24 décembre 2026 ·
Statut : prototype pédagogique (cluster local kind), **non destiné à décider de crédits réels**

> Format : Mitchell et al., *Model Cards for Model Reporting* (FAT* 2019), sections 1 à 9,
> complétées par la sécurité de la chaîne (section 10) et le cadre réglementaire (section 11).

## 1. Détails du modèle

- **Nom / version** : `scoring-model` v11, alias `champion` dans le Registry MLflow ; run
  `4c3a75382d574d50b276b1b4b0dc1195` (champion précédent : v10).
- **Type** : Pipeline scikit-learn (prétraitement + régression logistique, `C=0.1`,
  `class_weight=balanced`, `random_state=42`).
- **Sortie et décision** : P(bad), probabilité de mauvais payeur. Refus au-dessus du seuil
  **0,3182** (paramètre `decision_threshold` du run). Le seuil est inférieur à 0,5 car accorder à
  un mauvais payeur coûte 5, contre 1 pour refuser un bon payeur.
- **Artefacts** : modèle au format skops (MLflow), export ONNX (opset 17, SHA-256
  `4b7517525ab6398be391bb58404f8584bdb49502cace1ca070d43b99ddaa222e`), image
  `scoring-api:1.0.0-distroless` construite au Lab 8.
- **Traçabilité** : DVC (empreinte des données `e0b5e99c61c5045d1e41457999186a7c`), MLflow (run,
  pipeline KFP `11a49001-acbe-4d46-a436-6f67169b19c1`), Git (audit réalisé à partir de `5e278bb`).
  La v11 vient d'un réentraînement continu déclenché par une détection de dérive Evidently
  (part de variables en dérive : 0,15).
- **Auteurs / contact** : le binôme, via le dépôt Git du projet. **Licence du modèle** : aucune
  licence publiée (projet de cours). **Données** : CC BY 4.0. Hofmann, H. (1994). *Statlog (German
  Credit Data)*. UCI Machine Learning Repository. https://doi.org/10.24432/C5NC77

## 2. Usage prévu

- **Usage primaire** : démontrer une chaîne MLOps de scoring de crédit (entraînement, déploiement,
  surveillance, audit).
- **Utilisateurs visés** : les étudiants du binôme et leurs enseignants.
- **Usages interdits (hors périmètre)** :
  - accorder ou refuser un crédit réel à une personne ;
  - décider sans intervention humaine ;
  - appliquer le modèle à une autre population, un autre pays, une autre monnaie ou un autre
    produit (entreprise, immobilier) ;
  - évaluer l'employabilité, l'assurance, le logement ou toute autre situation hors crédit ;
  - présenter les explications SHAP comme des causes du défaut.

## 3. Facteurs

- **Attributs sensibles** : `age` (groupes `<25` et `>=25`), `personal_status` (combine sexe et
  situation familiale), `foreign_worker`.
- **Le modèle les utilise-t-il directement ?** **Oui, les trois** sont des variables d'entrée.
- **Proxies** : sans la colonne, le groupe reste devinable.

| Attribut | AUC du test de proxy | Variables les plus révélatrices |
|---|---|---|
| `age` | 0,77 | `housing` (0,69), `personal_status` (0,67), `employment` (0,63) |
| `personal_status` | 0,71 | `age` (0,64), `housing` (0,61), `employment` (0,61) |
| `foreign_worker` | 0,78 | `duration` (0,77), `property_magnitude` (0,67), `purpose` (0,67) |

- **Facteurs d'environnement** : conditions économiques, politique de crédit, monnaie (DM) et
  population de 1973-1975. Un écart avec la population servie fausse les probabilités.

## 4. Métriques

### Performance globale (200 demandes de test, seuil 0,3182)

| Mesure | Audit (`data/processed/test.csv`) | Run d'entraînement v11 (MLflow) | Tout refuser | Tout accepter |
|---|---|---|---|---|
| ROC AUC | non recalculée | 0,809 | 0,5 | 0,5 |
| Rappel (mauvais payeurs) | 0,867 | 0,883 | 1,000 | 0,000 |
| Précision | 0,444 | 0,421 | 0,300 | non définie |
| F1 | 0,588 | 0,570 | 0,462 | 0,000 |
| Accuracy | 0,635 | 0,600 | 0,300 | 0,700 |
| Taux de refus | 58 % | 63 % | 100 % | 0 % |
| Coût métier | **105** | 108 | 140 | 300 |

Les colonnes « Audit » et « Run » ne concordent pas (FP/FN : 65/8 contre 73/7). La cause n'est pas
établie : le run de réentraînement n'a pas nécessairement été évalué sur le même jeu que le
fichier local. L'audit d'équité et ses coûts se réfèrent à la colonne « Audit ».

### Performance par groupe

#### age

| Groupe | n | Défaut réel | Refus [IC 95 %] | TPR | FPR | Coût/demande |
|---|---|---|---|---|---|---|
| <25 | 39 | 49 % | 69 % [55 % ; 83 %] | 89 % | 50 % | 0,51 |
| >=25 | 161 | 25 % | 56 % [47 % ; 63 %] | 85 % | 46 % | 0,53 |

#### personal_status

| Groupe | n | Défaut réel | Refus [IC 95 %] | TPR | FPR | Coût/demande |
|---|---|---|---|---|---|---|
| female div/dep/mar | 61 | 33 % | 70 % [57 % ; 80 %] | 95 % | 59 % | 0,48 |
| male div/sep | 9 | 33 % | 67 % [33 % ; 100 %] | 100 % | 50 % | 0,33 |
| male mar/wid | 12 | 25 % | 58 % [25 % ; 88 %] | 67 % | 56 % | 0,83 |
| male single | 118 | 29 % | 52 % [42 % ; 60 %] | 82 % | 39 % | 0,53 |

#### foreign_worker

| Groupe | n | Défaut réel | Refus [IC 95 %] | TPR | FPR | Coût/demande |
|---|---|---|---|---|---|---|
| no | 6 | 17 % | 33 % [0 % ; 84 %] | 100 % | 20 % | 0,17 |
| yes | 194 | 30 % | 59 % [51 % ; 66 %] | 86 % | 47 % | 0,54 |

### Indicateurs d'équité

| Attribut | Écart de parité (refus) | Ratio de parité (refus) | Ratio d'acceptation (4/5) | Écart equalized odds |
|---|---|---|---|---|
| `age` | 0,133 | 0,807 | **0,698** | 0,042 |
| `personal_status` | 0,188 | 0,733 | **0,611** | 0,333 |
| `foreign_worker` | 0,259 | 0,562 | **0,611** | 0,274 |

Les trois ratios d'acceptation sont sous 0,8. La règle des 4/5 est un repère d'alerte, pas une
qualification juridique.

## 5. Données d'évaluation

- 200 demandes (20 % des 1 000), tirage avec `random_state=42`, 30 % de mauvais payeurs.
- **Effectifs** : `age` 39 / 161 ; `personal_status` 61 / 9 / 12 / 118 ; `foreign_worker` 6 / 194.
- **Limites statistiques** : les groupes de 6, 9 et 12 personnes ont des intervalles de confiance
  très larges ; aucune conclusion fiable à leur sujet. Une seule découpe train/test.

## 6. Données d'entraînement

- **Source** : Statlog German Credit (UCI), demandes d'une banque allemande, données 1973-1975,
  publiées en 1994, licence CC BY 4.0.
- **Taille** : 1 000 demandes au total, 800 dans le jeu d'entraînement initial. La v11 issue du
  réentraînement peut avoir utilisé en plus des données récentes du pipeline de dérive.
- **Représentativité** : données anciennes, d'une seule banque et d'un seul pays ; non
  représentatives d'une population actuelle.
- **Qualité des attributs sensibles** : `personal_status` mélange sexe et situation familiale ;
  des travaux (Grömping, 2019) ont signalé des erreurs de codage dans ce jeu, dont cette variable.
  `foreign_worker` est très déséquilibré.

## 7. Analyse quantitative

### Disparités observées

- Les moins de 25 ans sont plus refusés (69 % contre 56 %) et ont aussi un taux de défaut observé
  plus élevé (49 % contre 25 %). L'écart TPR/FPR reste faible.
- `female div/dep/mar` est le groupe le plus refusé (70 %, contre 52 % pour `male single`).
- `foreign_worker = yes` est plus refusé, mais le groupe de comparaison ne compte que 6 personnes.

### Stratégies d'atténuation

| Attribut | Stratégie | Coût | Refus | Écart de parité | Ratio d'acc. | Écart EO | Attribut utilisé en prod |
|---|---|---|---|---|---|---|---|
| age | champion | 105 | 58 % | 0,133 | 0,70 | 0,042 | oui |
| age | sans_attribut | 111 | 64 % | 0,154 | 0,60 | 0,094 | non |
| age | threshold_optimizer_accuracy | 248 | 7 % | 0,040 | 0,96 | 0,037 | oui |
| age | threshold_optimizer_cout | 120 | 60 % | 0,013 | 0,97 | 0,117 | oui |
| age | exponentiated_gradient | 116 | 64 % | 0,065 | 0,83 | 0,118 | non |
| personal_status | champion | 105 | 58 % | 0,188 | 0,61 | 0,333 | oui |
| personal_status | sans_attribut | 119 | 68 % | 0,172 | 0,49 | 0,389 | non |
| personal_status | threshold_optimizer_accuracy | 154 | 26 % | 0,199 | 0,74 | 0,529 | oui |
| personal_status | threshold_optimizer_cout | 100 | 65 % | 0,194 | 0,53 | 0,333 | oui |
| personal_status | exponentiated_gradient | 118 | 65 % | 0,140 | 0,64 | 0,333 | non |
| foreign_worker | champion | 105 | 58 % | 0,259 | 0,61 | 0,274 | oui |
| foreign_worker | sans_attribut | 107 | 62 % | 0,129 | 0,74 | 0,119 | non |
| foreign_worker | threshold_optimizer_accuracy | 178 | 20 % | 0,034 | 0,96 | 0,559 | oui |
| foreign_worker | threshold_optimizer_cout | 103 | 57 % | 0,077 | 0,85 | 0,136 | oui |
| foreign_worker | exponentiated_gradient | 110 | 64 % | 0,144 | 0,71 | 0,141 | non |

**Décision retenue** : aucune stratégie n'est déployée ; le champion reste en place pour l'usage
pédagogique uniquement. Raisons : les méthodes à seuils par groupe utilisent l'attribut sensible au
moment de décider (traitement différencié) ; `exponentiated_gradient` corrige `age` (0,83) au prix
de +10,5 % de coût et d'un écart equalized odds plus grand ; aucune méthode n'atteint 0,8 pour
`personal_status`. Tout usage réel est exclu tant que ces écarts ne sont pas traités.

### Explicabilité (SHAP, LinearExplainer, log-odds)

- **Variables les plus influentes** : `checking_status` (0,534), `savings_status` (0,278),
  `installment_commitment` (0,253), `credit_history` (0,247), `purpose` (0,230).
- **Rang des attributs sensibles** (sur 20) : `personal_status` 6e (0,229), `foreign_worker` 16e
  (0,042), `age` 17e (0,037).
- **Refus net** (demande 230, P = 0,884) : `checking_status <0` (+0,63), `other_payment_plans =
  bank` (+0,52) ; `personal_status = male single` pousse vers l'accord (-0,19).
- **Acceptation nette** (demande 160, P = 0,032) : `checking_status = no checking` (-0,68),
  `installment_commitment = 1` (-0,54).
- **Cas limite** (demande 807, P = 0,318, accord) : changer **uniquement** `age` vers `<25`,
  `personal_status` vers `female div/dep/mar` ou `male div/sep`, ou `foreign_worker` vers `yes`
  fait basculer la décision.

Ces explications décrivent le modèle entraîné (pipeline scikit-learn), pas une causalité.

## 8. Considérations éthiques

- **Biais historiques** : les décisions et la population de 1973-1975 peuvent refléter des
  discriminations de l'époque, que le modèle reproduirait.
- **Discrimination directe** : les attributs sensibles sont des entrées du modèle ; le cas limite
  montre qu'ils peuvent à eux seuls changer une décision.
- **Discrimination indirecte** : les proxies (AUC 0,71 à 0,78) la maintiennent même sans ces colonnes.
- **Coût social des erreurs** : un faux positif prive de crédit une personne solvable ; un faux
  négatif peut endetter une personne qui ne pourra pas rembourser. La matrice 5:1 reflète le point
  de vue du prêteur, pas celui du demandeur.

## 9. Mises en garde et recommandations

- Ne pas utiliser ce modèle pour une décision réelle ni l'automatiser sans recours humain.
- Avant tout usage réel : données récentes et représentatives ; avis juridique sur l'usage des
  attributs sensibles ; nouvelle évaluation d'équité sur des groupes suffisamment grands ; revue
  humaine obligatoire des refus et des cas proches du seuil ; information et droit de contestation
  du demandeur ; suivi périodique de l'équité et de la dérive.

## 10. Sécurité de la chaîne

- **Image** : passage à Docker Hardened Image (distroless, utilisateur 65532, sans shell). Trivy :
  67 HIGH / 0 CRITICAL avant, 21 HIGH / 0 CRITICAL après (20 système sans correctif publié, 1 Python :
  `setuptools` 70.3.0, CVE-2025-47273, corrigé en 78.1.1). Cette image est construite et publiée dans
  le registre local ; elle n'est pas l'image déployée en production.
- **ModelScan 0.8.8** : pickle piégé détecté (1 CRITICAL, `posix.system`), pickle du modèle sans
  alerte, fichier ONNX ignoré car il n'est pas un pickle. Le champion est au format skops
  (type à approuver : `numpy.dtype`).
- **RBAC** : `k8s/rbac-scoring.yaml` appliqué. `scoring-sa` ne monte pas de jeton ; `kubectl auth
  can-i` : créer des pods **non**, lister les secrets **non**, lire `s3-credentials` dans `scoring`
  **oui**, dans `storage` **non**. L'overlay Git de production lui affecte ce ServiceAccount
  (effectif après fusion et synchronisation Argo CD).
- **Secrets** : External Secrets Operator 2.11.0 (API v1). SecretStore `course-secrets` valide,
  ExternalSecret `s3-credentials` synchronisé toutes les minutes ; valeurs identiques à la source
  (empreintes comparées) et Secret recréé après suppression.

## 11. Cadre réglementaire

- **AI Act** (règlement (UE) 2024/1689) : utilisé pour évaluer la solvabilité de personnes
  physiques, ce système serait à **haut risque** (annexe III, point 5 b). Les obligations
  correspondantes s'appliquent à partir du **2 décembre 2027** (report introduit par le règlement
  (UE) 2026/1744). Le prototype pédagogique n'est pas mis sur le marché.
- **RGPD, article 22** : une décision de crédit entièrement automatisée exige des garanties
  (intervention humaine, expression du point de vue, contestation). Voir CJUE C-634/21 (SCHUFA,
  7 décembre 2023) et C-203/22 (27 février 2025) sur l'explication de la logique sous-jacente.
- Détail et checklist : `reports/compliance-ai-act.md`.
