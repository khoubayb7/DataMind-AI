# Plan de tests et d’audit — DataMind AI

## Objectif et périmètre

Vérifier l’ingestion, le profilage, le nettoyage contrôlé, DuckDB, la politique SQL en lecture, l’exécution bornée, Text-to-SQL, les synthèses, les graphiques, les exports et l’état Streamlit. Les tests automatisés utilisent des doubles déterministes pour le LLM ; ils ne requièrent ni clé Groq réelle ni accès réseau.

## Commandes

Depuis la racine du dépôt, sous PowerShell :

```powershell
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m compileall -q src app.py pages tests
git diff --check
```

Le smoke test HTTP facultatif de l’interface consiste à lancer `streamlit run app.py --server.headless true --server.port 8510`, puis vérifier `/_stcore/health` et la page racine.

## Matrice de validation

| Domaine | Scénarios couverts | Test(s) |
|---|---|---|
| Ingestion | séparateurs `;` et `,`, UTF-8/BOM, CP1252, vide, mal formé, XLSX multi-feuilles, types textuels, erreur de lecture sans chemin absolu | `test_file_loader.py` |
| Schéma et identifiants | détection prudente des dates, mesures, catégories, textes et identifiants numériques/à zéros initiaux | `test_schema_detector.py` |
| Profilage et anomalies | manquants, colonnes vides/constantes, doublons, statistiques, dates, outliers IQR et signaux d’identifiants | `test_profiler.py`, `test_anomaly_detector.py` |
| Nettoyage | aperçu/confirmation, refus, restauration, valeurs manquantes, conversions, dates ambiguës, catégories et protection des identifiants | `test_cleaner.py` |
| DuckDB et exécution | schéma, remplacement, lecture analytique, résultat vide, limite de lignes, rejeu de validation, timeout | `test_duckdb_manager.py`, `test_query_executor.py` |
| Validation SQL | lectures valides, CTE, colonne/table inconnue, SQL mal formé/multiple, écritures, administration, sources externes et fonctions non autorisées | `test_sql_validator.py` |
| Fournisseur LLM et parsing | clé absente, configuration timeout invalide, erreurs réseau/auth/quota/timeout, réponses JSON mal formées, ambiguïté et rejet SQL | `test_llm_engine.py`, `test_text_to_sql.py` |
| Synthèse | chiffres non étayés, causalité, erreurs JSON, résultats vides/insuffisants et calculs réels | `test_result_summarizer.py` |
| Graphiques | barres, secteurs, courbes, histogramme, nuage, résultats nuls/vides, catégories nombreuses et données SQL réelles | `test_chart_generator.py` |
| État et exports | nouvel import, effacement historique, réinitialisation confirmée, CSV vide, neutralisation de formules, rapport Markdown | `test_session_state.py`, `test_session_controls.py`, `test_history_exports.py` |
| Parcours intégré | import → profil → aperçu de nettoyage → SQL validé/exécuté → comparaison Pandas → graphique → synthèse, sur le CSV réel et un CSV explicitement synthétique ; rendu de chacune des cinq pages | `test_end_to_end.py` |

## Jeu synthétique

`test_end_to_end.py` crée dans son répertoire temporaire un fichier nommé `SYNTHETIC_test_mixed_dataset.csv`. Il contient des identifiants textuels avec zéros initiaux et une longue suite de chiffres, une date, une catégorie, une mesure et un commentaire. Il est créé uniquement pendant le test et supprimé par pytest avec le répertoire temporaire.

## Vérifications de sécurité

- Aucun test n’appelle Groq : les erreurs HTTP et réseau sont simulées au niveau du client.
- Le secret sentinelle et un chemin factice sont recherchés dans les erreurs et les logs capturés.
- `.env` est vérifié comme ignoré et absent de l’index Git ; sa valeur n’est ni lue ni affichée dans le rapport.
- Le code applicatif est inspecté pour les appels de logging/`print`, `eval()` et `exec()`.
- Le SHA-256 du CSV réel est comparé avant et après le parcours intégré ; le fichier est aussi vérifié absent du diff Git.
- Les requêtes de lecture du test intégré sont exécutées via `TextToSQLService`, donc soumises au validateur et à l’exécuteur existants.

## Limites de ce plan

Le parcours Text-to-SQL et la synthèse intégrés utilisent un fournisseur factice : ils valident le contrat et les calculs locaux, pas la qualité d’une réponse réelle de Groq. Le contrôle des chiffres de synthèse vérifie leur présence dans les résultats, mais ne constitue pas une preuve sémantique complète que chaque chiffre est associé à la bonne proposition. Le timeout DuckDB repose sur l’interruption d’une connexion dans le processus courant, pas sur une isolation de processus. Les tests d’interface Streamlit sont des tests AppTest et ne remplacent pas une campagne multi-navigateurs réelle.
