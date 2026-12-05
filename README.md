# DataMind AI

Application universitaire d’analyse exploratoire de fichiers CSV/XLSX avec profilage qualité, nettoyage contrôlé et assistant conversationnel Text-to-SQL. Les calculs sont exécutés localement par Pandas et DuckDB ; le modèle de langage propose des requêtes et explique les résultats après calcul.

> DataMind AI est une application conversationnelle avec un pipeline contrôlé. Ce projet ne prétend pas être un agent autonome.

## Objectifs

- permettre à une personne non spécialiste d’importer et comprendre un fichier tabulaire ;
- présenter le schéma, les valeurs manquantes et les signaux d’anomalie sans corriger les données en silence ;
- autoriser des transformations seulement après aperçu et confirmation ;
- rendre les questions en langage naturel traçables jusqu’au SQL et aux résultats ;
- offrir des tableaux, des visualisations adaptées et des synthèses prudentes.

## Fonctionnalités

- Import de CSV (détection/choix du séparateur et encodages UTF-8, UTF-8-SIG, CP1252) et de classeurs XLSX (choix de feuille).
- Conservation des colonnes CSV sous forme textuelle à l’import, notamment les identifiants et zéros initiaux.
- Profilage : dimensions, types probables, complétude, valeurs distinctes, statistiques, fréquences, doublons et anomalies indicatives.
- Nettoyage contrôlé : aperçu avant/après, confirmation, journal et restauration du brut.
- Dashboard calculé sur le dataset actif, avec filtres et graphiques exploratoires.
- Assistant Groq Text-to-SQL : JSON structuré, validation du SQL, exécution DuckDB bornée, tableau, graphique compatible et synthèse des résultats.
- Historique temporaire de session, export CSV des résultats, rapport de profilage JSON/Markdown et rapport d’analyse Markdown.
- Réinitialisation du dataset soumise à confirmation. Les données ne sont pas persistées sur disque par l’application.

## Architecture

```text
app.py                         Routeur multipage Streamlit
pages/                         Présentation et interactions utilisateur
src/ingestion/                 Chargement CSV/XLSX et inférence prudente
src/profiling/                 Profilage et détection d’anomalies
src/cleaning/                  Transformations contrôlées
src/database/                  DuckDB, validation SQL et exécution bornée
src/ai/                        Fournisseur LLM, Text-to-SQL et synthèse
src/dashboard/                 Composition des indicateurs du Dashboard
src/visualization/             Sélection et génération Plotly
src/ui/                        État de session, présentation et exports
tests/                         Tests unitaires, intégration et AppTest
docs/                          Documentation métier, technique et QA
```

Le détail des responsabilités et des flux se trouve dans [docs/architecture.md](docs/architecture.md). Les pages Streamlit s’appuient sur `src/` au lieu de recopier les calculs métier.

## Technologies

Python, Streamlit, Pandas, DuckDB, SQLGlot, Plotly Express, Groq, python-dotenv, openpyxl et pytest. Les versions requises sont listées dans [`requirements.txt`](requirements.txt). Aucun service de base de données externe n’est nécessaire. Ollama n’est pas implémenté.

## Prérequis

- Python 3.11 ou supérieur ; la configuration actuellement validée est Python 3.14.2 sous Windows.
- `pip` et un environnement virtuel.
- Une clé Groq est nécessaire uniquement pour envoyer des questions à l’assistant. L’import, le profilage, le nettoyage, le Dashboard et les tests fonctionnent sans clé.

## Installation

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Configuration de Groq

Copiez le modèle d’environnement puis éditez `.env` localement :

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Sous macOS/Linux, utilisez `cp -n .env.example .env` pour ne pas écraser un fichier `.env` déjà présent.

Renseignez `GROQ_API_KEY` dans `.env`. Le dépôt contient seulement le nom de variable avec une valeur vide dans `.env.example` ; `.env` est ignoré par Git. Ne copiez jamais votre clé dans le code, un ticket, une capture ou un commit.

Réglages disponibles :

| Variable | Usage | Valeur par défaut |
|---|---|---|
| `LLM_PROVIDER` | Fournisseur disponible | `groq` |
| `GROQ_API_KEY` | Secret d’accès API | vide dans `.env.example` |
| `GROQ_MODEL` | Identifiant de modèle Groq | `openai/gpt-oss-20b` |
| `LLM_TIMEOUT_SECONDS` | Délai maximal du client | `30` |

Lorsque l’assistant est utilisé, la question et le schéma sont transmis au fournisseur. Le prompt ne transmet pas le DataFrame complet : il peut inclure jusqu’à trois exemples de certaines colonnes catégorielles considérées à faible risque. Après une exécution, la synthèse reçoit un extrait borné des résultats. N’importez pas de données sensibles sans vérifier au préalable les règles de votre établissement et du fournisseur.

## Lancement

```powershell
streamlit run app.py
```

Ouvrez l’adresse locale affichée par Streamlit. Importez un fichier depuis **Accueil / Import**, puis consultez les pages Dashboard, Data Profiling, Data Cleaning et AI Assistant.

## Tests et vérifications

```powershell
python -m pytest -q
python -m compileall -q src app.py pages tests
```

La suite actuelle compte 131 tests réussis sur Python 3.14.2 ; voir [docs/test_report.md](docs/test_report.md) pour les scénarios, les limites et les tests non exécutés. Le parcours intégré utilise le CSV du dépôt et un second fichier synthétique créé temporairement par pytest. Les appels à Groq sont simulés dans les tests.

## Dataset de démonstration

Le fichier `fichier-subvdeg-2025-au-format-data-gouv.csv` est un petit extrait observé de la commune de Manosque : 13 lignes, 16 colonnes, séparateur `;`, encodage CP1252. Ces dimensions décrivent ce fichier, pas les futurs imports. Certains identifiants ressemblent à de la notation scientifique et plusieurs champs sont vides ; l’application ne reconstruit pas les identifiants. Voir [l’audit](docs/dataset_audit.md), le [dictionnaire](docs/data_dictionary.md) et les [questions analytiques](docs/analytical_questions.md).

## Limites connues

- L’extrait de démonstration est trop petit et trop local pour représenter les subventions françaises ou établir des effets causaux.
- Les descriptions métier de champs ambigus, unités, dates et identifiants doivent être confirmées avec le producteur des données.
- Une validation syntaxique et de sécurité SQL n’assure pas que le modèle a interprété correctement l’intention métier.
- Le contrôle des chiffres d’une synthèse n’est pas une preuve complète de sa justesse sémantique ; le tableau SQL et sa requête restent les références.
- La disponibilité, les quotas et les réponses de l’API Groq dépendent du fournisseur. Ollama, les rapports PDF et un agent autonome ne sont pas inclus.
- L’application n’ajoute pas de limite de taille spécifique à `file_loader` ; un déploiement doit fixer ses limites d’upload et de mémoire.
- Le timeout DuckDB par interruption n’est pas une isolation forte de processus.
- Les tests ont été exécutés sous Python 3.14.2 sur Windows ; les autres versions/systèmes n’ont pas été validés dans une matrice CI.

## Documentation

- [Architecture et flux](docs/architecture.md)
- [Sécurité SQL](docs/sql_security.md)
- [Text-to-SQL et fournisseur](docs/text_to_sql.md)
- [Visualisations](docs/visualization.md)
- [Synthèse des résultats](docs/result_summarizer.md)
- [Audit et plan de tests](docs/test_plan.md) · [rapport QA](docs/test_report.md)
- [Guide de soutenance](docs/soutenance.md) · [FAQ technique](docs/faq.md)
