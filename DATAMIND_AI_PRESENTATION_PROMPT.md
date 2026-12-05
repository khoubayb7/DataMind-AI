# DATAMIND AI — MASTER PROMPT POUR LA PRÉSENTATION DE SOUTENANCE

> Document autonome destiné à Claude. Il décrit l’état du projet constaté dans le workspace DataMind-AI au 5 décembre 2026. Les chiffres du CSV ont été recalculés à partir du fichier fourni. Les résultats de tests sont ceux consignés dans `docs/test_report.md` et n’ont pas été relancés pour rédiger ce document.

---

# PARTIE 1 — ANALYSE DU PROJET RÉEL

## 1.1 Objet et périmètre

DataMind AI est une application multipage Streamlit d’analyse exploratoire de fichiers tabulaires. Elle vise à rendre l’inspection des données et certaines questions analytiques accessibles à un utilisateur qui ne rédige pas lui-même le SQL. Son assistant conversationnel transforme une question en requête DuckDB, sous validation, puis présente les résultats et une synthèse.

Le projet est une application conversationnelle avec un pipeline contrôlé. Il ne s’agit pas d’un agent autonome. Les statistiques et agrégations sont calculées par Pandas ou DuckDB. Le LLM propose des requêtes et formule des explications à partir de résultats calculés ; il n’est pas le moteur de calcul.

## 1.2 Technologies effectivement présentes

- Python ; le rapport QA indique Python 3.14.2 sous Windows comme environnement testé.
- Streamlit pour les pages, la navigation et l’état de session.
- Pandas pour les DataFrames, le chargement tabulaire, le profilage et les résultats.
- DuckDB comme moteur analytique embarqué, avec une connexion en mémoire et une table active `dataset`.
- SQLGlot pour parser le SQL DuckDB, inspecter son AST et appliquer les contrôles du validateur.
- Plotly Express pour les graphiques.
- Groq comme fournisseur LLM implémenté derrière le protocole `LanguageModel`.
- `python-dotenv` pour charger la configuration locale ; `openpyxl` pour XLSX ; pytest pour les tests.

Les contraintes de versions inscrites dans `requirements.txt` sont des plages, pas toutes des versions d’exécution. Le rapport QA indique notamment Pandas 3.1.2, DuckDB 1.5.6, SQLGlot 29.0.1, Streamlit 1.68.0 et Plotly 6.9.0 pour son environnement. N’annonce pas ces versions comme versions universelles du projet.

Ollama, une base distante, un agent autonome et un export PDF ne sont pas implémentés.

## 1.3 Architecture réelle

- `app.py` configure la navigation Streamlit.
- `pages/0_Accueil.py` réalise l’import et l’aperçu.
- `pages/1_Dashboard.py` présente les indicateurs et graphiques exploratoires.
- `pages/2_Data_Profiling.py` montre le profil et les alertes.
- `pages/3_Data_Cleaning.py` présente les opérations de nettoyage avec prévisualisation et confirmation.
- `pages/4_AI_Assistant.py` gère la question, le statut, le SQL, les résultats, les exports, les graphiques et la synthèse.
- `src/ingestion/` lit CSV/XLSX et infère prudemment des types sans changer les cellules source CSV.
- `src/profiling/` calcule le profil et les signaux d’anomalie.
- `src/cleaning/` conserve le brut et les versions transformées, contrôle les aperçus et journalise les opérations.
- `src/database/` installe DuckDB, valide et exécute les requêtes de lecture.
- `src/ai/` construit les prompts, utilise l’adaptateur LLM, parse les réponses et résume les résultats.
- `src/dashboard/`, `src/visualization/` et `src/ui/` portent les services du dashboard, les graphiques, l’état et l’historique.

Flux synthétique :

```text
CSV/XLSX → ingestion → DataFrame brut et actif → profilage / dashboard / nettoyage contrôlé
question → contexte de schéma → Groq → JSON structuré → validation SQLGlot
         → revalidation → DuckDB en mémoire → DataFrame résultat → Plotly + synthèse
```

## 1.4 Import, profilage et nettoyage

Le chargeur accepte les extensions `.csv` et `.xlsx`. Le CSV est lu comme texte (`dtype=str`, valeurs vides conservées comme chaînes vides), détecte ou accepte un séparateur parmi `;`, `,` et tabulation et essaie UTF-8/UTF-8-SIG et CP1252. Pour XLSX, l’utilisateur peut choisir une feuille ; le code avertit que des cellules déjà enregistrées comme nombres peuvent avoir perdu des zéros initiaux ou de la précision avant l’import.

Le détecteur de schéma distingue notamment identifiant, mesure numérique probable, date candidate, séquence de dates, catégorie et texte. Il n’altère pas le DataFrame. Le profil rapporte dimensions, valeurs manquantes/distinctes, complétude, doublons, statistiques numériques et fréquences. Les alertes sont indicatives.

Le nettoyage propose entre autres doublons exacts, espaces, conversion de types, parsing date explicite, valeurs manquantes, harmonisation manuelle des catégories et signalement IQR. Les aperçus sont soumis à confirmation ; le brut demeure restaurable. Les identifiants ne sont pas convertibles en nombres. Le parsing de champs de référence exige une confirmation de sémantique. Les valeurs aberrantes signalées ne sont pas automatiquement supprimées.

## 1.5 Assistant IA, SQL et contrôles

`src/ai/prompt_builder.py` fournit au modèle le schéma physique, des types probables, des descriptions provisoires pour certains champs et des exemples limités de catégories à faible risque. Les colonnes identifiantes et celles dont le nom suggère des données sensibles sont écartées des exemples. La question et le schéma sont envoyés à Groq quand l’assistant est utilisé ; le DataFrame complet n’est pas envoyé par le prompt Text-to-SQL. Le prompt de synthèse reçoit un extrait borné des résultats.

La réponse attendue est un JSON strict avec statut, SQL, explication, type de graphique et éventuelle demande de clarification. Le service rejette les demandes de modification avant exécution et gère hors-périmètre et clarification.

`src/database/sql_validator.py` parse le dialecte DuckDB avec SQLGlot. Il accepte une seule expression `SELECT` (y compris `WITH ... SELECT`), vérifie les tables, les colonnes et une liste d’autorisations de fonctions, et bloque notamment les sources externes. `QueryExecutor` revalide avant exécution, vérifie l’empreinte de schéma, limite à 1 000 lignes par défaut et utilise un timeout de 5 secondes par défaut. Ce timeout dans le même processus n’est pas une isolation forte.

`src/ai/result_summarizer.py` limite l’extrait transmis, vérifie que les nombres mentionnés se trouvent dans les résultats ou métadonnées transmis et écarte certaines formulations causales. Ce filtre ne prouve pas que chaque chiffre est associé au bon fait ni que toute l’interprétation est sémantiquement correcte. Le SQL et le tableau restent les éléments vérifiables.

## 1.6 Dataset et résultats vérifiés

Fichier : `fichier-subvdeg-2025-au-format-data-gouv.csv`, extrait de subventions associatives concernant la commune de Manosque.

Statistiques recalculées directement depuis le CSV :

- 13 lignes, 16 colonnes ; séparateur `;`, encodage CP1252 compatible ;
- 208 cellules au total, 39 cellules vides (18,75 %), complétude 81,25 % ;
- `rnaBeneficiaire`, `idRAE`, `dispositifAide` sont entièrement vides (13 cellules chacune) ;
- 0 doublon complet ; 12 noms de bénéficiaire distincts ; un seul nom d’attribuant ;
- somme `montant` = 2 117 632,32 ; moyenne ≈ 162 894,79 ; médiane = 36 000 ; min = 10 000 ; max = 1 314 950 ;
- `pourcentageSubvention` vaut 1 sur les 13 lignes.

L’unité du champ `montant` reste à confirmer pour ce fichier. Le montant maximum est un signal IQR atypique documenté, pas une erreur établie. La documentation citée dans l’audit mentionne un seuil supérieur à 23 000 €, tandis que le CSV contient 10 000 et 15 000 : divergence à signaler.

Les dates et identifiants nécessitent de la prudence : `dateConvention` inclut `01/01/1974`, syntaxiquement valide mais atypique ; `referenceDecision` ressemble à une date mais ne doit pas être supposée être une date métier ; `datesPeriodeVersement` mêle dates seules et listes de dates ISO reliées par `/`. Plusieurs identifiants sont littéralement en notation scientifique et une valeur porte un espace insécable terminal. Leur éventuelle altération n’est pas démontrée par le seul fichier et le code ne reconstruit pas leurs chiffres.

Ce petit fichier d’une seule commune ne permet pas de généraliser aux associations françaises ni d’évaluer causalement l’effet des subventions.

## 1.7 Tests consignés et statut de vérification

`docs/test_report.md` consigne 131 tests réussis et 0 échec, `compileall` réussi et un smoke test Streamlit avec HTTP 200 et health `ok`. Il rapporte un parcours intégré déterministe sur le CSV réel et un dataset synthétique, ainsi que le rendu des cinq pages via AppTest. Il rapporte aussi des scénarios de refus SQL, limites, erreurs LLM simulées, export et contrôle des synthèses.

Le même rapport précise que les appels réels au réseau Groq n’ont pas été exécutés, que Python 3.11–3.13 et d’autres OS n’ont pas été testés, et qu’aucune matrice CI n’est rapportée. Présente ces résultats comme consignés par le rapport, pas comme une nouvelle exécution de Claude. Pour une soutenance, relancer la suite sur le commit final et remplacer le statut par le résultat réel si cette vérification est faite.

## 1.8 Limites importantes

- Petit échantillon local à Manosque, sans portée nationale ni inférence causale.
- Dictionnaire métier incomplet ou ambigu pour certains champs ; unité monétaire à confirmer.
- Identifiants potentiellement affectés par leur représentation, sans restauration sûre depuis le seul fichier.
- SQL valide et autorisé ne garantit pas la bonne interprétation de la question.
- Filtrage des chiffres de synthèse utile mais incomplet sémantiquement.
- Timeout DuckDB pratique, mais pas une isolation forte.
- Le chargeur ne fixe pas de plafond de taille dédié selon le rapport QA.
- Appels réels Groq et compatibilité multi-environnements non validés dans le rapport.
- Aucune capture d’écran, présentation existante ou PDF n’a été trouvée dans le dépôt au moment de l’audit.

---

# PARTIE 2 — INSTRUCTIONS GÉNÉRALES POUR LE POWERPOINT

## Objectif

Créer une soutenance universitaire en français, crédible et techniquement précise, qui raconte : problème → données → démarche → conception → réalisation → démonstration → preuves → limites → conclusion. La présentation doit démontrer le fonctionnement réel, sans marketing exagéré.

## Format et design

- Exactement 15 diapositives, au format 16:9.
- Direction artistique Modern Tech / Data Science : bleu nuit `#101827`, bleu profond `#172554`, bleu `#2563EB`, cyan `#06B6D4`, blanc et gris clair.
- Typographie lisible à distance (Inter, Aptos ou Calibri selon disponibilité), contraste élevé, marges régulières.
- Alterner fonds clairs et quelques diapositives techniques sombres.
- Une idée principale par diapositive ; privilégier schémas, captures réelles, chiffres vérifiés et textes courts.
- Notes orales en français naturel pour chaque diapositive ; durée globale visée : environ 20 minutes.
- Ne pas inventer d’identité académique. Écrire `[À COMPLÉTER : ...]`.
- Chaque nombre présenté doit avoir une source identifiable. Ne pas transformer une unité supposée en fait.

## Règles de preuves

1. Le code fourni est la référence pour le fonctionnement ; le CSV original pour les chiffres ; le rapport d’exécution pour le statut des tests.
2. Distinguer réalisé, rapporté comme testé, non vérifié et perspective.
3. N’invente aucune fonctionnalité, statistique, performance, capture ni résultat LLM.
4. Ne prétends pas que l’IA réalise les calculs : DuckDB/Pandas calculent, le LLM génère/explique.
5. Ne dis pas que les données ne quittent jamais l’appareil : Groq reçoit la question, le schéma, quelques exemples catégoriels filtrés ; la synthèse reçoit un extrait borné des résultats.
6. Ne prétends pas que le validateur empêche toute attaque ou que la synthèse est garantie exacte.
7. Si une donnée manque, conserve le placeholder ou indique `[À CONFIRMER]`.
8. N’utilise que des captures authentiques du projet. Ne génère pas de fausse interface. Si aucune capture n’est jointe, conserve les placeholders ci-dessous.
9. Aucun secret : ne jamais afficher `.env`, clé API, jeton ou information confidentielle.

## Structure imposée

Garde exactement les titres et l’ordre des 15 diapositives détaillés dans la partie 3. Le texte visible doit rester concis ; les notes orales contiennent les nuances et compléments. N’ajoute pas de diapositives qui changent la numérotation.

---

# PARTIE 3 — CONTENU COMPLET DES 15 DIAPOSITIVES

## Diapositive 1 — DataMind AI : rendre l’analyse de données plus accessible

**Objectif :** présenter le projet et identifier la soutenance sans inventer les informations manquantes.

**Contenu à afficher :**
- DataMind AI
- Application conversationnelle d’exploration de données avec génération et validation de SQL
- Projet de fin d’études — `[À COMPLÉTER : formation]`
- `[À COMPLÉTER : nom(s) des étudiant·e·s]`
- `[À COMPLÉTER : établissement]` · `[À COMPLÉTER : encadrant·e]`
- Année universitaire : `[À COMPLÉTER]` · Date : `[À COMPLÉTER]`

**Visuel et disposition :** composition épurée ; titre très lisible ; motif abstrait discret de données/requête, sans illustration d’interface fictive. Réserver un emplacement logo facultatif : `[LOGO ÉTABLISSEMENT — À INSÉRER]`.

**Notes orales :** présenter le sujet et annoncer le fil : partir du fichier réel, expliquer le pipeline, montrer les garde-fous et terminer par les résultats et les limites. Ne pas attribuer les contributions à un étudiant sans information vérifiée.

## Diapositive 2 — Plan de la présentation

**Objectif :** donner au jury une carte simple de l’exposé.

**Contenu à afficher :**
1. Problème et objectifs
2. Données et qualité
3. Solution et architecture
4. Text-to-SQL, validation et résultats
5. Tests, limites et perspectives

**Visuel et disposition :** cinq étapes reliées par une ligne ou un chemin visuel ; aucun paragraphe.

**Notes orales :** expliquer que la présentation suit le parcours depuis les besoins jusqu’aux preuves. Transition : commencer par la difficulté d’interroger un fichier lorsqu’on ne maîtrise pas SQL.

## Diapositive 3 — Problématique : interroger les données sans maîtriser SQL

**Objectif :** formuler le problème auquel répond l’application.

**Contenu à afficher :**
- Explorer un tableau demande de connaître ses colonnes, ses types et ses limites.
- Répondre à une question analytique exige souvent de formuler correctement une requête SQL.
- Une réponse n’est utile que si son calcul est traçable et ses limites visibles.

**Question centrale :**
> Comment permettre à un utilisateur de poser des questions sur un fichier tabulaire en langage naturel, tout en gardant les calculs vérifiables et le SQL contrôlé ?

**Visuel et disposition :** question utilisateur → obstacle SQL/schéma → résultats traçables. Pas de statistiques génériques sur l’adoption de l’IA.

**Notes orales :** rattacher le problème à l’usage concret du projet : le besoin n’est pas de remplacer une base métier, mais de faciliter l’exploration descriptive d’un tableau. La difficulté comprend également la qualité et l’interprétation des données.

## Diapositive 4 — Objectifs et périmètre de DataMind AI

**Objectif :** distinguer ce que l’application réalise de ce qu’elle ne prétend pas faire.

**Contenu à afficher :**

**Objectifs réalisés dans l’application :**
- Importer CSV/XLSX et prévisualiser le contenu.
- Profiler les colonnes et signaler des points à examiner.
- Explorer des indicateurs et des graphiques.
- Prévisualiser et confirmer les transformations.
- Poser une question, consulter le SQL et obtenir un résultat calculé.

**Périmètre :** application conversationnelle à pipeline contrôlé ; pas un agent autonome.

**Visuel et disposition :** cinq capacités en étapes, puis un encadré de périmètre.

**Notes orales :** préciser que les objectifs correspondent aux pages et services existants. Ollama, PDF et agent autonome ne sont pas livrés ; ils ne doivent pas apparaître comme acquis.

## Diapositive 5 — Dataset : un extrait de subventions à Manosque

**Objectif :** décrire la donnée réellement utilisée et circonscrire sa portée.

**Contenu à afficher :**
- Fichier : `fichier-subvdeg-2025-au-format-data-gouv.csv`
- Domaine : aides/subventions associatives ; organisme observé : commune de Manosque
- **13 lignes · 16 colonnes**
- CSV `;` · encodage CP1252 compatible
- Variables illustratives : `nomBeneficiaire`, `montant`, `conditionsVersement`, `dateConvention`, `datesPeriodeVersement`
- Portée : extrait local, insuffisant pour représenter les subventions françaises

**Visuel et disposition :** cartes KPI pour dimensions et encodage ; mini schéma des colonnes (texte, identifiant, mesure, date candidate), sans inventer de relations ni de clé primaire. Petit extrait optionnel limité à quelques colonnes non sensibles.

**Notes orales :** dire que les 13 observations sont des lignes du fichier, pas nécessairement toute la population des aides. `montant` est traité analytiquement comme numérique, mais l’unité applicable à ce fichier doit être confirmée.

## Diapositive 6 — Profil de qualité : faits, signaux et incertitudes

**Objectif :** présenter le diagnostic sans transformer une alerte en erreur certaine.

**Contenu à afficher :**
- 208 cellules ; 39 vides (**18,75 %**) ; complétude **81,25 %**
- 3 colonnes entièrement vides : `rnaBeneficiaire`, `idRAE`, `dispositifAide`
- 0 doublon complet ; 12 noms de bénéficiaire distincts
- Identifiants en notation scientifique : représentation observée, altération éventuelle à vérifier
- `dateConvention` comprend `01/01/1974` : valeur atypique, mais syntaxiquement lisible
- `referenceDecision` et les séquences de `datesPeriodeVersement` demandent une interprétation prudente

**Visuel et disposition :** barre de complétude et liste de trois alertes colorées par nature : fait de format / signal / question métier. Éviter un tableau dense de 16 colonnes.

**Notes orales :** définir la complétude comme cellules non vides divisées par cellules totales. Expliquer que le fichier ne prouve pas que l’identifiant est faux : il montre seulement une notation scientifique. Ne pas corriger les valeurs ni découper les dates sur `/` par supposition. Mentionner que l’audit documentaire relève également un écart entre le seuil annoncé de 23 000 € et deux montants de 10 000 et 15 000.

## Diapositive 7 — La solution : explorer, comprendre, questionner

**Objectif :** présenter les capacités concrètes de l’application et l’utilisateur visé.

**Contenu à afficher :**
- Import et aperçu du fichier
- Profilage et alertes de qualité
- Dashboard exploratoire
- Nettoyage prévisualisé, confirmé et journalisé
- Assistant : question → SQL visible → résultat → graphique adapté → synthèse

**Utilisateurs visés :** personnes qui veulent explorer un fichier tabulaire sans écrire directement chaque requête SQL.

**Visuel et disposition :** cinq blocs fonctionnels autour du dataset actif ; utiliser des captures réelles si fournies.

**Notes orales :** expliquer la valeur : réduire les étapes techniques pour explorer un tableau, sans masquer la requête. L’application ne remplace pas la validation métier de la donnée.

## Diapositive 8 — Workflow réel : du fichier au résultat consultable

**Objectif :** montrer le parcours utilisateur complet et les branches non conversationnelles.

**Contenu à afficher :**

```text
Importer CSV/XLSX
      ↓
DataFrame brut en mémoire → profilage / dashboard
      ↓                         ↓
nettoyage prévisualisé     question utilisateur
et confirmé                    ↓
                         prompt + schéma
                               ↓
                         Groq → JSON
                               ↓
                    validation SQLGlot
                               ↓
                 DuckDB en mémoire : dataset
                               ↓
              tableau → Plotly si pertinent
                    + synthèse bornée
```

**Visuel et disposition :** diagramme de flux à deux parcours convergeant sur le dataset actif ; distinguer les calculs locaux de l’appel fournisseur.

**Notes orales :** décrire la durée de vie des données : état de session et mémoire dans le parcours normal, sans base persistante créée par l’application. Lorsqu’on utilise Groq, certaines informations quittent le processus local ; détailler cela à la diapositive 10.

## Diapositive 9 — Architecture : interface, logique métier et services

**Objectif :** expliquer les composants réels et leurs rôles.

**Contenu à afficher :**
- **Streamlit** : navigation et pages utilisateur
- **Pandas** : tableaux, profilage et résultats
- **DuckDB** : SQL analytique local en mémoire
- **SQLGlot** : parse et validation AST du SQL
- **Groq** : proposition de SQL et synthèse
- **Plotly Express** : graphiques des agrégations et résultats
- `src/` sépare ingestion, profilage, nettoyage, base, IA, dashboard, visualisation et UI

**Visuel et disposition :** schéma en couches fidèle : pages Streamlit → services `src/` → Pandas/DuckDB/SQLGlot/Groq/Plotly. Flèches d’appel explicites ; montrer Groq comme service externe.

**Notes orales :** souligner la séparation entre interface et logique métier. DuckDB/Pandas font les calculs. Groq ne doit pas être dessiné comme une base de données et Plotly ne calcule pas les agrégations métier.

## Diapositive 10 — Text-to-SQL : de la question à une requête contextualisée

**Objectif :** expliquer précisément la contribution et les données transmises au modèle.

**Contenu à afficher :**
1. Question utilisateur
2. Schéma physique + types probables + descriptions prudentes
3. Exemples limités de certaines catégories à faible risque
4. Appel Groq, réponse JSON structurée
5. SQL validé puis exécuté localement

**Exemple pédagogique à afficher :**
- Question : « Quelle est la somme des valeurs de `montant` dans ce fichier ? »
- SQL illustratif à confirmer en exécutant l’application :
  `SELECT SUM(TRY_CAST(montant AS DOUBLE)) AS montant_total FROM dataset`
- Résultat recalculé sur le CSV : `2 117 632,32` (unité à confirmer)

Indiquer clairement « exemple SQL illustratif » si la requête n’est pas issue d’une capture ou d’un journal d’exécution réel. Ne pas attribuer cette requête exacte au LLM sans preuve.

**Visuel et disposition :** pipeline en cinq étapes, avec un encadré « le modèle propose ; DuckDB calcule ».

**Notes orales :** expliquer que le prompt ne transmet pas le DataFrame entier pour Text-to-SQL. Il transmet la question, le schéma et quelques exemples filtrés. Les colonnes d’identifiants et celles potentiellement sensibles sont exclues des exemples. La synthèse reçoit ensuite un extrait borné des résultats. Cette transmission à Groq doit être prise en compte avant d’utiliser des données sensibles.

## Diapositive 11 — Sécurité SQL : autoriser, revalider, borner

**Objectif :** exposer les protections effectivement codées et leurs limites.

**Contenu à afficher :**

**Contrôles implémentés :**
- SQLGlot parse une instruction DuckDB unique.
- Seuls `SELECT` et `WITH … SELECT` sont acceptés.
- Table/dataset, colonnes et fonctions sont contrôlés.
- Sources externes et commandes non autorisées sont rejetées.
- Revalidation avant exécution et contrôle de l’empreinte du schéma.
- Limite par défaut : 1 000 lignes ; timeout par défaut : 5 secondes.

**Limite :** le timeout dans le même processus n’est pas une isolation forte ; validation syntaxique et autorisation ne garantissent pas le sens métier.

**Visuel et disposition :** question → parse AST → règles/schéma → autorisé ? → DuckDB borné ; branche rejet claire. Étiqueter les contrôles d’après le code, pas comme une garantie de sécurité absolue.

**Notes orales :** expliquer que la sécurité ne repose pas seulement sur des mots interdits. Le parseur construit un AST et le validateur limite l’expression à une lecture sur le dataset actif. L’exécuteur valide de nouveau. Cela réduit les opérations dangereuses, mais ne constitue pas un bac à sable de processus indépendant.

## Diapositive 12 — Dashboard et visualisations adaptées

**Objectif :** illustrer l’exploration et la conversion des résultats en graphiques.

**Contenu à afficher :**
- KPI disponibles selon le schéma et les valeurs analysables
- Filtres catégoriels quand appropriés
- Graphiques exploratoires calculés sur le dataset actif
- Assistant : graphique choisi à partir des types et cardinalités du résultat ; tableau si aucun graphique ne convient
- Plotly Express pour les figures

**Visuel et disposition :** `[CAPTURE 06 — Dashboard et visualisations]` dans une grande zone. Si la capture manque, remplacer par un schéma conceptuel de sélection, sans fausse interface. Montrer un graphique sur bénéficiaire seulement s’il est issu du code/dataset chargé et avec axe/unité explicités ou « unité à confirmer ».

**Notes orales :** distinguer les visualisations du dashboard de celles dérivées des résultats SQL. Le générateur examine les types et la cardinalité des résultats et peut choisir barres, ligne sur dates reconnues, nuage de points, histogramme, secteur restreint ou aucun graphique. Ne pas dire que chaque requête produit forcément un graphique.

## Diapositive 13 — Démonstration réelle : les étapes à montrer

**Objectif :** guider une démonstration reproductible sans fabriquer de captures.

**Contenu à afficher :**
- 1. Importer le CSV réel et lire les métadonnées
- 2. Montrer le profil et les alertes
- 3. Poser une question analytique simple
- 4. Vérifier le SQL affiché et le statut
- 5. Lire le tableau avant la synthèse
- 6. Montrer un refus ou une clarification si le temps le permet

**Zones de capture :**
- `[CAPTURE 01 — Accueil / Import et aperçu du CSV]`
- `[CAPTURE 02 — Data Profiling : valeurs manquantes et alertes]`
- `[CAPTURE 03 — Saisie d’une question dans l’assistant]`
- `[CAPTURE 04 — SQL généré et statut de validation]`
- `[CAPTURE 05 — Résultat du SQL et synthèse]`

**Disposition :** ne pas entasser les cinq captures sur une seule diapositive si elles deviennent illisibles. Utiliser une capture principale réelle sur la diapositive et garder les autres comme support de démonstration ou les remplacer dans les notes par un ordre de navigation. Aucun fichier image n’étant fourni ici, conserver les placeholders jusqu’à insertion manuelle.

**Notes orales :** scénario suggéré : somme des valeurs de `montant`, puis consultation du SQL et du tableau. Ne pas annoncer le texte exact que Groq retournera sans capture/réponse figée. Préciser que la valeur d’unité reste à confirmer. Si Groq est indisponible, présenter une capture réelle antérieure ou les tests simulés en indiquant leur nature ; ne pas faire passer un faux modèle pour Groq.

## Diapositive 14 — Tests, résultats et limites observées

**Objectif :** présenter des preuves reproductibles et leur périmètre.

**Contenu à afficher :**

**Selon `docs/test_report.md` :**
- 131 tests réussis, 0 échec (exécution rapportée)
- `compileall` réussi ; smoke test Streamlit `/` HTTP 200 et health `ok`
- Parcours intégré sur le CSV fourni et un dataset synthétique
- Pages rendues par AppTest ; scénarios LLM simulés

**Non testé selon le rapport :**
- appels réseau Groq réels et clé/quota réels
- autres OS et Python 3.11–3.13
- matrice CI multi-environnements

**Résultats du fichier :** 13 × 16 ; complétude 81,25 % ; somme `montant` 2 117 632,32, unité à confirmer.

**Visuel et disposition :** trois colonnes « tests consignés », « données observées », « non vérifié » ; une note visible « résultat de rapport QA, non relancé pour cette présentation » si aucun nouvel essai n’a eu lieu.

**Notes orales :** ne pas dire « nous venons de relancer 131 tests » à moins qu’une exécution récente ait effectivement été faite et sauvegardée. Expliquer que le rapport décrit les scénarios et l’environnement Python 3.14.2/Windows. Les tests simulés vérifient l’intégration contrôlée, pas la qualité d’une réponse réelle du fournisseur.

## Diapositive 15 — Conclusion : une analyse plus accessible, avec des limites visibles

**Objectif :** conclure sur la contribution, le résultat et les prochaines étapes réalistes.

**Contenu à afficher :**

**Contribution :**
- un parcours intégré d’import, profilage, exploration et nettoyage contrôlé ;
- un assistant qui rend le SQL et le résultat consultables ;
- des contrôles avant l’exécution et des limites explicites.

**À poursuivre :**
- confirmer le dictionnaire métier et les unités à la source ;
- mesurer la qualité Text-to-SQL sur un jeu de questions de référence ;
- renforcer l’isolation et fixer une politique de taille d’import ;
- élargir les tests de compatibilité.

**Merci pour votre attention — Questions**

**Visuel et disposition :** trois contributions et trois pistes, puis conclusion sobre.

**Notes orales :** conclure que le projet rend certaines analyses descriptives plus accessibles tout en exposant le SQL et les limites. Le petit extrait ne permet pas de conclusion générale. Présenter les pistes comme futures, pas comme fonctions livrées. Inviter le jury aux questions.

---

# PARTIE 4 — GUIDE D’INTÉGRATION DES CAPTURES

Aucune capture d’écran n’était présente dans le dépôt audité. Claude doit conserver ces emplacements jusqu’à ce que de vraies images soient fournies ; il ne doit ni générer ni maquiller une interface.

| ID | Diapositive | Sujet à capturer dans l’application réelle | Cadrage suggéré | Légende / preuve |
|---|---:|---|---|---|
| CAPTURE 01 | 13 | Accueil / Import et aperçu du CSV | 16:9, zone centrale visible, nom de fichier non sensible | Import local et aperçu des lignes |
| CAPTURE 02 | 6 ou 13 | Data Profiling avec colonnes vides et alertes | 16:9 ou recadrage large, texte lisible | Profil calculé sur le CSV chargé |
| CAPTURE 03 | 13 | Question entrée dans AI Assistant | Capture large de la zone de conversation | Question réellement saisie |
| CAPTURE 04 | 10 ou 13 | SQL retourné avec statut de validation | Capture dédiée au panneau SQL | SQL affiché par l’application ; identifier s’il s’agit d’une vraie réponse Groq |
| CAPTURE 05 | 13 | Tableau des résultats et synthèse | Capture large, chiffres lisibles | Résultat de la requête exécutée |
| CAPTURE 06 | 12 | Dashboard et graphique réel | 16:9, inclure titre, axes et filtre éventuel | KPI/visualisation calculés sur le dataset actif |

Consignes de capture : masquer la clé API, les chemins privés, les informations personnelles et toute donnée non nécessaire. Conserver le nom de la page et assez de contexte pour prouver qu’il s’agit de l’application réelle. Ne pas recadrer les axes ou légendes d’une manière qui changerait l’interprétation.

---

# PARTIE 5 — INFORMATIONS À COMPLÉTER ET CONTRÔLE FINAL

## Informations académiques manquantes

- `[À COMPLÉTER : noms et prénoms des membres]`
- `[À COMPLÉTER : établissement, faculté/département, formation]`
- `[À COMPLÉTER : nom et titre de l’encadrant·e]`
- `[À COMPLÉTER : année universitaire et date de soutenance]`
- `[À COMPLÉTER : répartition réelle des contributions, si souhaitée]`
- `[À COMPLÉTER : logo officiel]`

## Vérifications à faire avant export final

- Vérifier que le code fourni est bien la version soutenue et relire les modules liés aux diapositives.
- Vérifier que les chiffres affichés concordent avec le CSV effectivement joint.
- Relancer les tests sur le commit final si un résultat de test récent est annoncé ; joindre la sortie ou mettre à jour le rapport.
- Obtenir et insérer les captures authentiques, ou laisser les placeholders visibles.
- Confirmer auprès de la source l’unité et le sens métier des champs ambigus avant de les présenter comme établis.
- Vérifier que le PowerPoint comporte exactement 15 diapositives, les notes orales, un rendu lisible en projection et aucun secret.

---

# QUESTIONS PROBABLES DU JURY — PRÉPARATION ORALE

Prépare des réponses courtes et fondées sur le code pour les questions suivantes. Les éléments ci-dessous sont des axes de réponse : confirme-les dans les fichiers joints avant de les reprendre. Si un point n’est pas confirmé, conserve `[À CONFIRMER]`.

1. **Pourquoi avoir choisi DuckDB ?** — Il fournit un moteur SQL analytique embarqué et en mémoire pour interroger le DataFrame installé sous `dataset`. Ne prétends pas que le projet a comparé ses performances à d’autres moteurs.
2. **Quel est le rôle de Pandas par rapport à DuckDB ?** — Pandas porte les DataFrames, l’ingestion et une partie du profilage ; DuckDB exécute les requêtes SQL analytiques de l’assistant et du dashboard.
3. **Que valide SQLGlot ?** — Le validateur parse le dialecte DuckDB, impose une lecture unique, contrôle tables, colonnes et fonctions autorisées. Cela ne garantit pas que la requête exprime correctement l’intention métier.
4. **Le SQL généré peut-il supprimer ou modifier les données ?** — Le service attend une requête de lecture, le validateur n’accepte que `SELECT`/`WITH ... SELECT`, puis l’exécuteur revalide. Les demandes de modification sont rejetées. Ne décris pas cela comme une sécurité absolue.
5. **Quelles informations sont envoyées à Groq ?** — Pour Text-to-SQL : question, schéma et exemples limités de catégories admissibles ; pas le DataFrame complet dans ce prompt. Pour la synthèse : extrait borné des résultats et métadonnées. Mentionner la dépendance à un fournisseur externe.
6. **Comment éviter les chiffres inventés dans la synthèse ?** — Le code vérifie que les nombres formulés se trouvent parmi les résultats/métadonnées fournis et écarte certaines formulations. Ce garde-fou ne prouve pas l’association sémantique correcte entre nombre et fait.
7. **Pourquoi ne pas réparer les identifiants en notation scientifique ?** — Le CSV seul ne permet pas de retrouver avec certitude les chiffres d’origine. Le code conserve les chaînes et ne fabrique pas de reconstruction.
8. **Pourquoi `referenceDecision` n’est-elle pas traitée comme une date ?** — Le nom désigne une référence ; une forme qui ressemble à une date ne suffit pas à confirmer la sémantique. Il faut le dictionnaire source ou une validation métier.
9. **Que signifie la somme 2 117 632,32 ?** — C’est la somme des chaînes numériques de la colonne `montant` converties pour le calcul, sur les 13 lignes du CSV. L’unité associée à ce fichier doit être confirmée ; ce chiffre ne se généralise pas.
10. **Que prouvent les 131 tests ?** — Le rapport QA fourni consigne une suite réussie dans son environnement, des parcours déterministes et des scénarios simulés. Il ne prouve pas qu’un vrai appel Groq fonctionne ni la qualité générale du Text-to-SQL.
11. **Le timeout DuckDB protège-t-il complètement l’application ?** — Non. Il borne les requêtes dans le même processus, mais n’est pas une isolation forte. Une isolation de processus et des limites de ressources explicites seraient des améliorations.
12. **Peut-on généraliser les résultats aux aides françaises ?** — Non. Le fichier comporte 13 lignes d’un seul organisme attribuant à Manosque ; il s’agit d’une exploration de ce fichier, sans échantillonnage représentatif ni variable d’impact.
13. **Quelles fonctionnalités ne sont pas livrées ?** — Ollama, agent autonome, export PDF et appels réels Groq testés ne font pas partie des capacités établies par le dépôt/rapport. Claude doit confirmer la liste dans les fichiers avant de la présenter.
14. **Comment traiteriez-vous une question ambiguë sur les dates ?** — L’assistant peut demander une clarification ; l’utilisateur doit préciser la variable pertinente. Ne pas choisir automatiquement `referenceDecision` ou découper les séquences de `datesPeriodeVersement`.
15. **Quelles sont les prochaines améliorations prioritaires ?** — Valider le dictionnaire et les unités auprès de la source, mesurer la qualité sur un jeu de questions de référence, fixer un plafond d’import, renforcer l’isolation et étendre les tests multi-environnements. Présenter ces éléments comme des perspectives.

---

# INSTRUCTION FINALE POUR CLAUDE

Lis l’intégralité de ce document et les fichiers du projet qui l’accompagnent. Vérifie le code, le dataset, les tests rapportés et les captures réellement disponibles. Crée une présentation PowerPoint éditable en français, en respectant exactement les 15 diapositives et le contenu projet-spécifique ci-dessus. Utilise uniquement des faits vérifiables. Conserve les placeholders lorsque les informations ou captures manquent. N’invente aucun résultat, test, fonctionnalité ou écran. Ajoute les notes orales et les questions probables du jury avec des réponses fondées sur les sources. Si une contradiction apparaît entre ce document et les fichiers, fais primer le code pour le fonctionnement et le CSV pour les chiffres, puis signale la contradiction dans les notes ou le rapport d’accompagnement.
