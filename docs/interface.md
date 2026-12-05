# Interface Streamlit et état de session

## Navigation

`app.py` déclare cinq pages : Accueil / Import, Dashboard, Data Profiling, Data Cleaning et AI Assistant. Les pages s’appuient sur les modules de `src/` pour l’ingestion, les calculs, le SQL, les graphiques, le nettoyage et les synthèses.

## Données et état

Les DataFrames brut et actif, le `CleaningSession`, le gestionnaire DuckDB, les métadonnées d’import et l’historique IA sont conservés dans la session Streamlit. Un remplacement de dataset demande confirmation et ne remplace l’ancien état qu’après réussite de l’ingestion et de l’enregistrement DuckDB. Il efface l’historique relatif à l’ancien dataset.

Une transformation de nettoyage devient active seulement après confirmation. La version approuvée est publiée dans DuckDB et l’historique IA est réinitialisé. La copie brute reste restaurable. L’historique garde au plus 20 réponses et peut être effacé. La réinitialisation du dataset actif requiert une confirmation, ferme DuckDB et vide les données de cette session.

Le Dashboard compose les fonctions de schéma, profilage, SQL DuckDB et visualisation. Ses filtres s’appliquent à une copie de travail et ne modifient pas les données de session.

## Assistant et périmètre de transmission

Sans clé Groq, l’interface reste utilisable pour l’import, le profilage, le Dashboard et le nettoyage ; l’envoi d’une question à l’assistant n’est pas disponible. Lorsqu’il est configuré, l’assistant transmet au fournisseur la question et le schéma, avec au plus trois exemples courts de certaines catégories considérées à faible risque. Après exécution, le résumeur reçoit un extrait borné des résultats. Le DataFrame complet n’est pas envoyé. L’usage de données confidentielles nécessite néanmoins une validation de la politique de l’établissement et du fournisseur.

## Exports

Les résultats SQL s’exportent en CSV UTF-8 avec BOM, y compris quand ils ne contiennent aucune ligne. Les valeurs textuelles susceptibles d’être exécutées comme formules de tableur sont neutralisées uniquement dans une copie d’export. Les profils sont téléchargeables en JSON et Markdown et identifient le fichier par son nom, sans chemin local. Un rapport d’analyse Markdown peut être téléchargé après une exécution, avec question, SQL, résultat et synthèse. Les exports n’incluent pas les variables de configuration ni les clés API.

## Tests de l’interface

Les tests AppTest rendent les cinq pages avec le CSV réel, sans appel au fournisseur, et testent la confirmation de réinitialisation. `test_end_to_end.py` vérifie séparément le pipeline fonctionnel complet sur le CSV réel et un CSV synthétique ; Text-to-SQL et synthèse y utilisent un modèle factice déterministe. Le rapport QA distingue ces tests d’un éventuel essai manuel avec une clé Groq.
