## Extension de Fatma Garali — `ext/gate-equite`

**Problème.** L'audit d'équité (Lab 8) était manuel. Un nouveau modèle pouvait désavantager
davantage un groupe et être publié quand même.

**Solution.** Un job GitHub Actions placé avant la construction de l'image :

`Lint + tests` et `Gate d'équité` → `Image scoring-api` → `Déploiement en staging`

Il reconstruit le jeu de test, vérifie son empreinte, fait décider le modèle ONNX publié et
calcule, par attribut sensible, le ratio entre le taux d'acceptation le plus bas et le plus
haut. Il bloque si ce ratio baisse de plus de 0,05 par rapport au champion v11 (ADR-0001).

**Résultats** (200 demandes de test).

| Seuil de décision | age | personal_status | Verdict |
|---|---|---|---|
| 0,3182 (champion v11) | 0,698 | 0,611 | passe |
| 0,2 (simulation) | 0,543 | 0,544 | bloqué |
| 0,6 (simulation) | 0,813 | 0,838 | passe |

En CI, la PR #17 (seuil 0,2) a fait échouer le gate : image et déploiement ignorés.

[À insérer : capture du pipeline vert (run #18) et capture du blocage (PR #17)]

**Limites.** Le champion reste sous la règle des 4/5 : le gate empêche l'aggravation, il ne
corrige pas l'inéquité. Sur un jeu aussi petit, une seule décision peut suffire à le
déclencher. `foreign_worker` n'est pas évaluable. La performance est jugée ailleurs.

**Suite possible.** Intervalle de confiance bootstrap, jeu d'évaluation plus grand, gate rendu
obligatoire pour fusionner.
