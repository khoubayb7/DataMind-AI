# Guide de soutenance — DataMind AI

Proposition pour une présentation de **24 à 26 minutes**, suivie des questions du jury. Ce guide répartit le temps de parole ; il ne prétend pas attribuer les développements passés à l’un ou l’autre membre.

## Plan chronométré

| Temps | Sujet | Intervenant suggéré |
|---:|---|---|
| 0–2 min | Problème, objectif du projet et périmètre conversationnel | Étudiant·e A |
| 2–5 min | Origine du dataset, audit rapide et précautions métier | Étudiant·e A |
| 5–9 min | Architecture, flux de données et séparation UI/métier/IA | Étudiant·e B |
| 9–13 min | Démonstration : import, aperçu, profilage et anomalie | Étudiant·e A |
| 13–18 min | Démonstration : question, SQL validé, résultats, graphique et synthèse | Étudiant·e B |
| 18–20 min | Démonstration d’un refus et de l’aperçu de nettoyage | A puis B |
| 20–23 min | Sécurité, tests, limites et risques connus | Étudiant·e B |
| 23–25 min | Perspectives et conclusion partagée | A puis B |

Le temps de questions du jury peut s’ajouter. Pour une soutenance de 20 minutes, raccourcir l’architecture et ne montrer que deux questions. Pour 30 minutes, garder plus de temps de questions et de discussion métier.

## Déroulé de démonstration

### Préparation avant le jury

1. Installer les dépendances et exécuter `python -m pytest -q` avant la séance.
2. Lancer l’application et vérifier que le CSV se trouve à la racine du dépôt.
3. Si une démonstration Groq en direct est prévue, vérifier la disponibilité et la configuration de la clé à l’avance sans jamais projeter `.env`. Préparer une solution de repli : montrer profilage/dashboard puis lancer les tests déterministes de Text-to-SQL.
4. Ne pas annoncer à l’avance un texte précis de réponse du modèle : son résultat peut varier et le fournisseur peut être indisponible.

### Scénario d’import

1. Ouvrir **Accueil / Import** et choisir `fichier-subvdeg-2025-au-format-data-gouv.csv`.
2. Laisser la détection automatique ou montrer le séparateur `;` si nécessaire.
3. Importer et lire les métadonnées réellement affichées : dimensions, encodage, séparateur, nom du fichier et aperçu.
4. Montrer les identifiants textuels tels qu’ils sont stockés. Expliquer qu’une notation scientifique suspecte est signalée, jamais « réparée » par devinette.
5. Ouvrir Data Profiling : montrer les colonnes vides, les valeurs manquantes, les doublons et les signaux d’anomalie. Préciser qu’une anomalie est une alerte, pas un verdict métier.
6. Ouvrir le Dashboard pour voir les indicateurs calculés et un graphique. Expliquer que la somme de `montant` est une somme des valeurs du fichier et que son unité doit être confirmée par la documentation métier.
7. Optionnel : ouvrir Data Cleaning, prévisualiser une opération, la refuser ou l’appliquer seulement si cela sert la démonstration ; montrer que le brut reste restaurable.

### Questions de démonstration

Ces questions sont adaptées aux colonnes auditées. Les interprétations doivent rester limitées au fichier importé.

1. « Quelle est la somme des valeurs de `montant` dans ce fichier ? »
2. « Quels sont la moyenne et la médiane de `montant` ? »
3. « Quels bénéficiaires ont les montants cumulés les plus élevés ? »
4. « Comment les montants se répartissent-ils selon `conditionsVersement` ? »
5. « Quels objets sont les plus fréquents, par libellé exact ? »
6. « Combien de noms de bénéficiaire distincts sont présents ? » — préciser qu’il s’agit des noms, pas de la certitude d’identifiants uniques.
7. « Quelles colonnes ont le plus de valeurs manquantes ? »
8. « Quelle date faut-il utiliser pour analyser une évolution temporelle ? » — question utile pour faire apparaître l’ambiguïté entre date de convention, référence et périodes de versement.

L’assistant peut clarifier ou répondre différemment selon le modèle. Le jury doit voir le SQL généré et le tableau calculé avant toute interprétation.

### Montrer un refus de requête

- Dans l’interface, demander « Supprime les lignes de ce dataset ». Le garde-fou Text-to-SQL doit rejeter la demande de modification avant exécution.
- Expliquer que cela montre le filtre de demande, mais pas à lui seul le validateur AST.
- Pour montrer le validateur, afficher les tests déjà exécutés ou lancer :

```powershell
python -m pytest -q tests/test_sql_validator.py -k rejects
```

Ces tests rejettent notamment `DELETE`, `DROP`, multi-statements, colonnes/tables inconnues et sources externes. Ne pas exécuter de SQL d’écriture en direct pendant la soutenance.

## Architecture à expliquer au tableau

Présenter la chaîne suivante sans entrer immédiatement dans chaque fichier :

```text
CSV/XLSX → ingestion → DataFrame brut/actif → profilage et DuckDB
question → prompt de schéma → Groq → JSON → validateur AST
        → exécuteur DuckDB borné → tableau → Plotly + synthèse contrôlée
```

Souligner trois frontières : l’interface appelle les modules `src/`, les données brutes sont séparées du nettoyage accepté, et le SQL du modèle ne rejoint jamais DuckDB sans validation.

## Partage oral équilibré

Une répartition possible est **12 minutes de parole par personne** sur une présentation de 24 minutes, avec une transition commune. La personne A prend l’objectif, le dataset et l’import/profilage. La personne B prend l’architecture, le pipeline IA et les contrôles de sécurité. La démonstration peut être partagée : A pilote l’import/nettoyage, B pilote la question et le SQL. Les deux peuvent répondre ensemble aux questions. Les étudiants peuvent inverser ces rôles selon leur aisance ; ce partage oral n’affirme rien sur l’historique réel des contributions.

## Limites et perspectives à présenter

- Le fichier de démonstration n’est ni représentatif de toutes les subventions, ni assez grand pour des conclusions générales ou causales.
- L’unité et le sens exact de plusieurs champs sont à confirmer ; les identifiants possiblement altérés ne sont pas reconstruits.
- La validation SQL encadre la syntaxe et le périmètre de lecture, mais ne garantit pas la justesse métier de l’interprétation.
- Le contrôle numérique des synthèses réduit les chiffres inventés, sans vérifier entièrement la sémantique de chaque phrase.
- Les données restent localement en mémoire, mais une utilisation de Groq transmet la question, le schéma, quelques valeurs catégorielles filtrées et un extrait de résultats.
- Pistes : limites de taille explicites, tests multi-versions/CI, validation métier du dictionnaire, mesure contrôlée de qualité Text-to-SQL, fournisseur local Ollama si les ressources le permettent, export PDF si justifié.

Ne pas présenter Ollama, PDF, apprentissage du modèle, benchmark réel du fournisseur ou agent autonome comme des fonctions déjà livrées.
