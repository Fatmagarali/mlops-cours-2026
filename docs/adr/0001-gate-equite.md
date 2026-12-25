# ADR-0001 — Bloquer en CI un modèle plus inéquitable que la référence

- **Statut :** proposé
- **Date :** 2026-12-25
- **Auteur(s) :** @Fatmagarali
- **Relu par :** [À compléter : pseudo GitHub de Zeyneb]
- **Périmètre :** extension ext/gate-equite
- **Liens :** PR #16 (gate), PR #17 (preuve du blocage, fermée sans fusion)

## Contexte

L'audit d'équité du Lab 8 est manuel : rien n'empêche de publier un modèle qui désavantage
davantage un groupe. Or le champion v11 est déjà sous la règle des 4/5 (ratio d'acceptation :
age 0,698 ; personal_status 0,611). La CI n'a accès ni à MLflow ni aux données DVC locales.
Le jeu de test est petit (200 demandes) et certains groupes comptent moins de 30 personnes.

## Options envisagées

| Option | Avantages | Inconvénients |
|---|---|---|
| Seuil absolu (ratio ≥ 0,8, règle des 4/5) | Repère connu | Bloquerait le champion actuel : plus aucune publication |
| Baisse maximale par rapport à la référence | Empêche l'aggravation, applicable tout de suite | Tolère l'inéquité existante |
| Ne rien faire (audit manuel) | Aucun travail | Une dégradation peut passer inaperçue |

## Décision

Un job « Gate d'équité » évalue le modèle ONNX réellement publié (`packaging/model/`) avant la
construction de l'image. Il bloque si le ratio d'acceptation d'un attribut sensible baisse de
plus de **0,05** par rapport à la référence (`governance/fairness_reference.json`, v11). Les
groupes de moins de 30 demandes sont ignorés. Le jeu de test est reconstruit en CI
(`src.download`, `src.prepare`) et son md5 comparé à celui de `dvc.lock`.

La marge de 0,05 est un choix de notre part, sans justification statistique.

## Conséquences

- **Positives :** contrôle automatique, sans MLflow ni cluster ; l'image n'est pas construite
  si le gate échoue ; la référence ne change que par une PR relue.
- **Négatives / dette acceptée :**
  - le gate ne rend pas le modèle équitable ;
  - il est sensible au bruit : pour `age`, un seul jeune accepté de moins (11 sur 39 au lieu de
    12) fait passer le ratio de 0,698 à environ 0,640, sous la limite de 0,648 ;
  - `foreign_worker` n'est pas évalué (6 demandes dans un groupe) ;
  - il ne juge pas la performance (le seuil 0,6 passe le gate) ;
  - la CI dépend du téléchargement du jeu de données ;
  - l'échec n'empêche pas de fusionner la PR, seulement de construire l'image.
- **Vérification :** 6 tests (`tests/test_fairness_gate.py`) ; au seuil 0,2 le gate bloque
  (age 0,543 ; personal_status 0,544), voir PR #17.
