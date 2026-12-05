# Architecture technique de DataMind AI

## Principes

- Application d’analyse conversationnelle, sans agent autonome.
- Les fichiers bruts et les identifiants restent inchangés à l’ingestion ; le nettoyage est séparé, prévisualisé et confirmé.
- Pandas et DuckDB calculent les résultats. Le LLM propose du SQL ou formule une synthèse à partir de résultats existants.
- Le SQL modèle est non fiable et ne peut être exécuté qu’après validation AST, vérification du schéma et revalidation juste avant exécution.
- Le dataset, la base et l’historique restent dans l’état de session/mémoire ; aucun stockage utilisateur persistant n’est créé par le parcours normal.

## Structure effectivement présente

```text
DataMind-AI/
├── app.py
├── pages/
│   ├── 0_Accueil.py
│   ├── 1_Dashboard.py
│   ├── 2_Data_Profiling.py
│   ├── 3_Data_Cleaning.py
│   └── 4_AI_Assistant.py
├── src/
│   ├── ingestion/       # file_loader.py, schema_detector.py
│   ├── profiling/       # profiler.py, anomaly_detector.py
│   ├── cleaning/        # cleaner.py
│   ├── database/        # duckdb_manager.py, sql_validator.py, query_executor.py
│   ├── ai/              # llm_engine.py, prompt_builder.py, text_to_sql.py, result_summarizer.py
│   ├── dashboard/       # dashboard_service.py
│   ├── visualization/   # chart_generator.py
│   └── ui/              # layout.py, session_state.py, history.py
├── prompts/
│   └── text_to_sql.txt
├── tests/
├── docs/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

Le prompt runtime est construit dynamiquement par `src/ai/prompt_builder.py`. Le fichier dans `prompts/` est un artefact de prompt/documentation et n’est pas le point d’entrée d’exécution. Il n’existe pas de module `utils/logging_config.py` ; l’application ne configure pas de journal applicatif qui sérialise les données.

## Responsabilités des modules

| Module | Responsabilité |
|---|---|
| `ingestion/file_loader.py` | Lire CSV/XLSX, gérer encodage/séparateur/feuille, valider la forme et retourner métadonnées. Les cellules CSV sont conservées comme texte. |
| `ingestion/schema_detector.py` | Inférer des types probables sans convertir le DataFrame ; identifier les colonnes d’identifiants avant les mesures. |
| `profiling/profiler.py` | Dimensions, valeurs manquantes/distinctes, complétude, doublons, statistiques, fréquences et exports JSON/Markdown. |
| `profiling/anomaly_detector.py` | Détecter des signaux IQR, dates, identifiants suspects, catégories rares et incohérences possibles ; aucune correction. |
| `cleaning/cleaner.py` | Produire des aperçus, n’appliquer qu’après confirmation, conserver brut/transformé et journaliser les opérations. |
| `database/duckdb_manager.py` | Gérer une connexion DuckDB en mémoire, la table `dataset` et son schéma. |
| `database/sql_validator.py` | Parser SQLGlot/DuckDB, autoriser les lectures, contrôler tables, colonnes et fonctions. |
| `database/query_executor.py` | Revalider les jetons SQL, appliquer limite de lignes et timeout, retourner un DataFrame. |
| `ai/llm_engine.py` | Protocole `LanguageModel`, configuration d’environnement et adaptateur Groq. Ollama reste futur. |
| `ai/prompt_builder.py` | Créer le contexte à partir du schéma et de valeurs catégorielles limitées/non identifiantes selon les règles du code. |
| `ai/text_to_sql.py` | Parser la sortie JSON, représenter ambiguïtés/hors-périmètre et imposer validation puis exécution. |
| `ai/result_summarizer.py` | Envoyer une vue bornée des résultats à l’interface LLM et filtrer chiffres non étayés/affirmations causales. |
| `dashboard/dashboard_service.py` | Composer schéma, profil, SQL local et graphiques pour le tableau de bord. |
| `visualization/chart_generator.py` | Choisir un graphique selon les types physiques des résultats ou n’en proposer aucun. |
| `ui/session_state.py`, `history.py`, `layout.py` | Gérer état de session, remplacements, historique, exports et éléments communs de présentation. |
| `pages/` | Présentation et appels aux services ; pas de duplication volontaire des traitements métier. |

## Vue d’ensemble du flux

```mermaid
flowchart LR
    U[Utilisateur] --> UI[Pages Streamlit]
    UI --> I[Ingestion CSV / XLSX]
    I --> S[DataFrame brut + métadonnées]
    S --> P[Profilage / schéma]
    S --> C[Nettoyage contrôlé]
    S --> D[DuckDB en mémoire : dataset]
    U --> Q[Question en langage naturel]
    Q --> PB[Prompt avec schéma et exemples limités]
    PB --> L[Groq si configuré]
    L --> J[Parsing JSON]
    J --> V[Validateur SQL AST]
    V --> E[Query Executor borné]
    D --> E
    E --> R[DataFrame résultat]
    R --> G[Plotly ou tableau]
    R --> RS[Synthèse LLM bornée et contrôlée]
    RS --> UI
    G --> UI
```

Les chemins de profilage et de nettoyage ne nécessitent pas de LLM. Les requêtes SQL de l’assistant suivent strictement le validateur/exécuteur avant de produire un résultat.

## Cycle de vie des données

1. `load_dataset` lit le contenu en mémoire et renvoie un DataFrame ainsi que des métadonnées. Les cellules CSV sont des chaînes ; les valeurs manquantes CSV sont conservées sous forme de chaînes vides.
2. `install_dataset` copie une version brute et une version active dans l’état Streamlit, crée une nouvelle connexion DuckDB en mémoire et ferme l’ancienne après réussite de l’installation.
3. Profilage et détection de schéma ne modifient pas le DataFrame source.
4. `CleaningSession` conserve brut et transformé. Une prévisualisation n’est pas active avant confirmation ; une révision acceptée republie le DataFrame dans `dataset`.
5. Une nouvelle importation efface l’historique/contextes du dataset précédent. L’effacement de session ferme DuckDB et vide l’état.

## Pipeline Text-to-SQL

```text
question
  → schéma DuckDB courant + types probables
  → question, consignes et échantillons catégoriels limités vers Groq
  → JSON strict (status, sql, explanation, chart_type, clarification_question)
  → validation SQLGlot (SELECT/WITH SELECT, schéma, table, fonctions)
  → revalidation par QueryExecutor
  → DuckDB en mémoire avec timeout et plafond de lignes
  → DataFrame de résultat
```

Une sortie invalide, ambiguë, hors périmètre, une demande de modification ou une référence inconnue ne passe pas à l’exécution. La validité syntaxique ne prouve pas que la requête répond au sens métier voulu : SQL et résultat restent visibles.

## Synthèse et visualisation

Le générateur de graphiques reçoit le résultat du Query Executor, pas le dataset source. Il privilégie barres, secteurs limités, courbe à dates natives, scatter ou histogramme selon types/cardinalité ; une table complexe reste tabulaire. Il ne complète pas les catégories et n’agrège pas silencieusement des lignes répétées.

Le résumeur transmet au modèle un extrait borné (maximum documenté dans `docs/result_summarizer.md`), puis contrôle les chiffres détectés, retire des affirmations non étayées et écarte la causalité non démontrée. Ce garde-fou n’est pas une preuve sémantique complète.

## Dépendances

| Dépendance | Raison |
|---|---|
| Python 3.11+ | Runtime prévu. |
| Streamlit | UI multipage et état par session. |
| Pandas | Tableaux de données, ingestion, profilage. |
| openpyxl | Lecture des fichiers XLSX via Pandas. |
| DuckDB | SQL analytique embarqué en mémoire. |
| SQLGlot | Analyse AST du dialecte DuckDB et qualification des colonnes. |
| Plotly Express | Graphiques interactifs. |
| Groq | Client API du fournisseur initial. |
| python-dotenv | Configuration locale depuis `.env`. |
| pytest | Tests unitaires et intégration. |

La liste et les versions minimales/maximales sont dans `requirements.txt`. Aucun SDK Ollama, framework d’agent, service DB distant ou générateur PDF n’est requis par la version actuelle.

## Documentation connexe

- [Politique SQL et limites](sql_security.md)
- [Fournisseur et pipeline Text-to-SQL](text_to_sql.md)
- [Sélection des graphiques](visualization.md)
- [Synthèse et contrôle des chiffres](result_summarizer.md)
- [Tests et bilan QA](test_plan.md) · [rapport](test_report.md)
