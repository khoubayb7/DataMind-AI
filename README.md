# DataMind AI

Application universitaire d’analyse de données assistée par IA. Le projet avance par phases ; cette première base fournit l’import CSV/XLSX, une détection prudente des types et une interface Streamlit minimale pour essayer l’import. L’intégration LLM et les pages analytiques viendront dans des phases ultérieures.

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

L’interface actuelle permet de charger un CSV ou un classeur XLSX et d’afficher un aperçu, les métadonnées d’import et les types probables. Les données restent en mémoire pendant la session et ne sont pas enregistrées par l’application.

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

## Configuration future

`.env.example` documente les variables destinées à une intégration LLM ultérieure. Aucune clé réelle n’est requise ou incluse dans cette phase.
