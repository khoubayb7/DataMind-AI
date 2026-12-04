# DataMind AI

Application universitaire d’analyse de données assistée par IA. Le projet avance par phases ; la base actuelle fournit l’import CSV/XLSX, le profilage, le nettoyage contrôlé et une exécution SQL DuckDB limitée et validée. L’intégration LLM et les pages analytiques complètes viendront dans des phases ultérieures.

## Prérequis

- Python 3.11 ou supérieur (l’environnement courant utilise Python 3.14).
- `pip`.

## Installation

Depuis la racine du projet, créez et activez un environnement virtuel :

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Sous macOS/Linux, remplacez l’activation par `source .venv/bin/activate`.

## Lancement

```powershell
streamlit run app.py
```

L’interface actuelle permet de charger un CSV ou un classeur XLSX, d’afficher un aperçu, les métadonnées d’import, les types probables et le profil de qualité, puis de télécharger les rapports JSON ou Markdown. La page **Nettoyage contrôlé** permet de prévisualiser, confirmer ou refuser des transformations et de restaurer la version brute. Les données restent en mémoire pendant la session et ne sont pas enregistrées par l’application.

## Tests

```powershell
python -m pytest -q
```

Les tests comprennent le vrai fichier `fichier-subvdeg-2025-au-format-data-gouv.csv`. Ils ne le modifient pas.

## Import depuis Python

```python
from src.ingestion.file_loader import load_dataset
from src.ingestion.schema_detector import detect_schema

dataframe, metadata = load_dataset("fichier.csv")
schema = detect_schema(dataframe)
```

Les valeurs CSV sont chargées en texte pour préserver notamment les identifiants, zéros initiaux et chaînes vides. Le détecteur fournit des types probables sans convertir les colonnes. Pour Excel, la conversion d’une cellule déjà stockée numériquement ne peut pas restaurer une précision ou des zéros déjà perdus dans le classeur ; les identifiants Excel devraient être stockés comme texte à la source.

## SQL analytique (phase 4)

Après l’import, le DataFrame actif est disponible dans la table DuckDB en mémoire `dataset`. Le module `src/database` valide l’AST SQL avec SQLGlot, vérifie le schéma et les colonnes, n’autorise que des lectures et impose une limite de lignes et un timeout. Voir [docs/sql_security.md](docs/sql_security.md) pour les règles et limites.

Exemple d’utilisation depuis Python :

```python
from src.database import DuckDBManager, QueryExecutor, SQLValidator

manager = DuckDBManager()
manager.register_dataframe(dataframe)
validator = SQLValidator(manager)
executor = QueryExecutor(manager, validator=validator)
result = executor.execute(validator.validate("SELECT COUNT(*) AS n FROM dataset"))
manager.close()
```

## Assistant Text-to-SQL (phase 5)

L’assistant utilise Groq lorsqu’une clé API est configurée. Copiez `.env.example` vers `.env`, puis ajoutez votre clé `GROQ_API_KEY`. Le fichier `.env` est ignoré par Git. Sans clé, les autres modules et leurs tests restent disponibles.

Les questions sont accompagnées du schéma actif et d’un petit échantillon non identifiant. Le SQL généré passe par le validateur SQL et l’exécuteur DuckDB avant tout calcul. La page **Assistant IA — Text-to-SQL** affiche la requête validée et ses résultats. Voir [docs/text_to_sql.md](docs/text_to_sql.md) pour le flux et les limites.
