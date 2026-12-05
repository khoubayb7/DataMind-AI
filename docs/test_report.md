# Rapport d’audit qualité et sécurité — DataMind AI

Date d’exécution : 4 décembre 2026 (heure locale du poste de travail).

## Résumé vérifiable

- Référence initiale avant ajout de scénarios d’audit : **118 tests réussis**.
- Dernière suite complète après corrections : **131 tests réussis, 0 échec**, en **6,79 s** lors de la v?rification de la phase 11.
- `compileall` : réussi.
- `git diff --check` : aucune erreur de whitespace ; Git affiche uniquement des avertissements de conversion LF/CRLF propres au checkout Windows.
- Smoke test serveur réel : Streamlit a démarré sur le port `8510`, `/` a répondu HTTP **200** et `/_stcore/health` a répondu `ok`. Le serveur a ensuite été arrêté.
- Versions testées : Python 3.14.2, pandas 3.1.2, DuckDB 1.5.6, SQLGlot 29.0.1, Streamlit 1.68.0, Plotly 6.9.0.

## Parcours intégré

Le parcours déterministe a été exécuté sur :

1. `fichier-subvdeg-2025-au-format-data-gouv.csv`, réellement présent dans le dépôt ;
2. un dataset de test temporaire explicitement synthétique, de structure différente.

Pour chaque source, le test charge le fichier, profile le DataFrame, crée un aperçu de nettoyage sans l’appliquer, installe les données dans DuckDB, fait produire une réponse Text-to-SQL factice, valide et exécute la requête, compare le résultat à une référence Pandas indépendante, génère un graphique à partir du résultat SQL, puis contrôle une synthèse factice. Les cinq pages Streamlit sont également rendues par AppTest avec le CSV réel et sans appel au fournisseur.

Le SHA-256 du CSV réel observé pendant l’audit est :

```text
d3fab1aed3774f78544ab4a6f07e4a54c6cc51ec33aa74b0d4321d6ca5a28443
```

Le parcours compare cette empreinte avant/après. `git diff --exit-code -- fichier-subvdeg-2025-au-format-data-gouv.csv` confirme également qu’aucune modification de ce fichier n’est présente dans le checkout.

## Résultats sécurité

- Les tests SQL rejettent les commandes d’écriture/administration, les multi-statements, les tables/colonnes inconnues, les erreurs de syntaxe, les sources externes et les fonctions hors liste d’autorisation. Le validateur est réappliqué juste avant l’exécution.
- Les tests de timeout et limite de lignes de DuckDB passent.
- Les identifiants du CSV réel et les longs identifiants avec zéros initiaux du dataset synthétique restent des chaînes ; ils ne passent pas par une conversion float.
- Les réponses du résumé contenant des chiffres absents des résultats sont filtrées dans les tests existants.
- Les erreurs LLM simulées couvrent absence de clé, authentification refusée, quota (429), timeout (408 et exception Python), service indisponible (5xx) et erreur réseau. Les sentinelles de secret et de chemin n’apparaissent pas dans le message ni dans `caplog`; le détail de l’exception fournisseur n’est pas chaîné à l’erreur présentée.
- `.env` est ignoré par `.gitignore` et n’est pas suivi par Git. Aucun secret n’a été lu ou inscrit dans ce rapport.
- Aucun appel de logging ou `print()` n’a été trouvé dans `src/` ou `pages/`. Aucun `eval()` ou `exec()` n’a été trouvé dans le code applicatif.
- Les textes pouvant être interprétés comme des formules de tableur sont neutralisés dans l’export CSV ; le DataFrame d’origine reste inchangé.

## Bugs identifiés et corrections

| Bug constaté pendant l’audit | Correction appliquée | Vérification |
|---|---|---|
| L’adaptateur LLM ne classait pas `TimeoutError` standard comme un timeout, sauf si le nom de classe se terminait par `timeout`. | Reconnaissance explicite de `TimeoutError` en plus des statuts 408/504 et classes provider dédiées. Détail provider supprimé de la chaîne d’exception exposée. | Tests paramétrés timeout Python et HTTP 408, sentinelles absentes du message/log. |
| Une erreur système de lecture de chemin local pouvait remonter son chemin absolu. | Conversion en `IngestionError` formulée avec le seul nom de fichier et contexte d’exception masqué. | Test d’erreur de lecture avec chemin factice privé. |
| Des cellules commençant par une formule de tableur pouvaient rester exécutables dans le CSV exporté. | Préfixe de neutralisation appliqué aux cellules textuelles et en-têtes uniquement dans une copie d’export. | Test d’injection de formule et assertion que le DataFrame source reste identique. |

Une première exécution des nouveaux tests a également échoué sur un mauvais séquencement du faux modèle dans le harnais de test. Ces deux échecs venaient du test et ont été corrigés. Le troisième échec a révélé le défaut de classification de timeout décrit ci-dessus. Après correction, les tests ciblés ont réussi (**34 passed**), puis la suite complète a été relancée (**131 passed**).

## Échecs et tests non exécutés

- Échecs de la dernière exécution complète : **aucun**.
- Tests de la dernière exécution complète : **131**.
- Appels réels au réseau Groq, vérification d’une vraie clé et quota réel : **non exécutés**. Les cas sont simulés ; aucun appel externe n’est requis ou prétendu.
- Tests sur Python 3.11–3.13, autres systèmes d’exploitation et navigateurs réels : **non exécutés** ; seule la configuration Python 3.14.2 de ce poste a été testée.
- PDF : non testé et non fourni ; le rapport d’analyse disponible est en Markdown.

## Risques restant ouverts

1. **Ressources à l’import :** aucun plafond de taille explicite propre à `file_loader` n’est défini. Un gros fichier peut consommer beaucoup de mémoire ; Streamlit applique ses paramètres d’upload, mais le déploiement doit fixer et documenter une limite adaptée.
2. **Timeout SQL :** l’interruption DuckDB dans le même processus est une protection pratique, pas une isolation forte contre une requête hostile ou coûteuse.
3. **Vérification sémantique des synthèses :** les nombres non présents dans la source sont filtrés, mais un nombre présent peut théoriquement être associé au mauvais fait. La synthèse doit rester accompagnée du tableau et du SQL consultables.
4. **Fournisseur externe :** la disponibilité, le quota réel, le comportement de journalisation du SDK et la qualité de génération dépendent de Groq et n’ont pas été audités par une requête réseau durant cette phase.
5. **Compatibilité :** les versions ciblées autres que l’environnement courant n’ont pas été exécutées dans une matrice CI.

## Fichiers créés ou modifiés dans cette phase

- Créés : `docs/test_plan.md`, `docs/test_report.md`, `tests/test_end_to_end.py`, `tests/test_llm_engine.py`.
- Modifiés : `src/ai/llm_engine.py`, `src/ingestion/file_loader.py`, `src/ui/history.py`, `tests/test_file_loader.py`, `tests/test_history_exports.py`, `docs/interface.md`.
