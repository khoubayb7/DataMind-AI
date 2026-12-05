# FAQ technique — préparation au jury

## Pourquoi DuckDB ?

DuckDB est un moteur SQL analytique embarqué : il permet d’exprimer des agrégations, filtres et tris de façon standard, sans installer ni administrer un serveur de base séparé. Dans cette application, la connexion est en mémoire et la table active s’appelle `dataset`. C’est adapté à un prototype local et à des fichiers de taille raisonnable. Pour un service multi-utilisateur ou de très gros fichiers, il faudrait revoir isolation, stockage, concurrence et limites de ressources.

## Pourquoi Text-to-SQL ?

Il donne à un utilisateur non spécialiste une manière naturelle de demander une analyse, tout en conservant une trace inspectable : question, SQL, validation et résultat. Le LLM traduit la demande ; Pandas/DuckDB effectuent les calculs. On peut ainsi comparer une requête et son résultat plutôt que demander au modèle de calculer dans son texte.

## Comment le SQL est-il sécurisé ?

SQLGlot analyse le dialecte DuckDB en AST. La politique accepte un unique `SELECT` ou `WITH ... SELECT`, vérifie les tables et colonnes contre le schéma actif et n’autorise qu’une liste explicite de fonctions. Les tables externes et l’accès externe DuckDB sont bloqués. `QueryExecutor` revalide le SQL et le schéma juste avant l’exécution, puis borne le temps et le nombre de lignes retournées. Les commandes d’écriture et d’administration ne sont jamais exécutées.

Ce contrôle réduit le risque mais ne rend pas une requête arbitrairement coûteuse impossible : la borne de lignes ne limite pas nécessairement le travail effectué avant le résultat et l’interruption n’est pas une isolation de processus.

## Que se passe-t-il si le LLM se trompe ?

Un JSON mal formé ou un statut incohérent est refusé. Une colonne/table inconnue, une fonction interdite, plusieurs statements ou une commande d’écriture est bloqué avant DuckDB. Une demande ambiguë peut recevoir une demande de précision. Une requête syntaxiquement valide peut toutefois répondre à la mauvaise interprétation métier ; l’utilisateur doit pouvoir vérifier le SQL et le tableau.

## Comment réduire les hallucinations ?

Les montants et agrégats proviennent de SQL/Pandas, pas du texte du modèle. Le résumeur reçoit une vue bornée des résultats réellement calculés. Les affirmations numériques sont comparées aux nombres présents dans les résultats/métadonnées et les affirmations non vérifiables sont retirées ; les formulations causales sont rejetées. C’est un contrôle partiel : la correspondance sémantique d’un nombre avec une phrase ou d’une catégorie reformulée n’est pas prouvée automatiquement.

## Pourquoi le dataset est-il limité ?

Le fichier fourni contient 13 lignes et 16 colonnes, avec une seule valeur observée pour l’organisme attribuant. Il s’agit d’un extrait local, pas d’un échantillon représentatif des associations françaises. `rnaBeneficiaire`, `idRAE` et `dispositifAide` sont vides dans ces lignes. Certains identifiants ont une apparence de notation scientifique et ne peuvent pas être reconstruits à partir du fichier seul. Des dates sont ambiguës ou atypiques. La définition et l’unité de certains champs doivent être confirmées avec le producteur.

L’audit relève aussi une divergence entre la fiche publique qui décrit un seuil de subvention supérieur à 23 000 et les valeurs de 10 000 et 15 000 présentes dans le fichier. Nous la signalons au lieu de modifier ou supprimer des lignes.

## Quelle différence entre SLM et LLM ?

SLM (*Small Language Model*) désigne généralement un modèle plus compact, nécessitant moins de ressources et souvent déployable localement. LLM (*Large Language Model*) désigne généralement un modèle de plus grande capacité et de coût de calcul supérieur, souvent servi par API. Il n’existe pas de seuil universel qui sépare précisément les deux. DataMind AI utilise actuellement Groq comme fournisseur hébergé ; aucun SLM local n’est livré.

## Pourquoi ne pas avoir choisi un agent autonome ?

Le périmètre validé est un assistant conversationnel à étapes explicites : prompt, génération JSON, validation SQL, exécution bornée et synthèse contrôlée. Un agent autonome introduirait des boucles de planification et d’utilisation d’outils supplémentaires, plus difficiles à limiter et à évaluer. La chaîne choisie est plus simple à expliquer et à tester ; elle n’est pas présentée comme un agent autonome.

## Comment le système s’adapte-t-il à un autre CSV ?

L’ingestion lit les en-têtes et valeurs du fichier, puis le détecteur infère des types probables sans convertir les colonnes. Le schéma DuckDB et le profil sont calculés pour chaque import ; ils alimentent le prompt et les contrôles SQL. Cela permet une adaptation technique à des colonnes différentes. La signification métier n’est pas automatiquement connue, et les identifiants ambigus, dates et montants peuvent nécessiter une clarification ou un nettoyage accepté.

## Les identifiants suspects sont-ils réparés ?

Non. Les cellules du CSV restent des chaînes ; une valeur comme `2,10401E+13` est conservée exactement comme dans le fichier. Le logiciel n’invente pas les chiffres éventuellement perdus avant l’import. Pour Excel, si une cellule identifiante a déjà été enregistrée comme nombre et a perdu sa précision ou ses zéros initiaux, l’import ne peut pas restaurer l’original.

## Les données restent-elles locales ?

Le fichier importé et la base DuckDB restent en mémoire locale pendant la session et ne sont pas écrits par défaut dans le dépôt. Si Groq est configuré, l’assistant transmet la question, le schéma, quelques exemples catégoriels limités et, pour la synthèse, un extrait borné des résultats. Le DataFrame complet n’est pas envoyé. L’usage de fichiers confidentiels doit être évalué selon la politique de l’établissement et celle du fournisseur.

## Les tests démontrent-ils la qualité de Groq ?

Non. Les tests vérifient le contrat du pipeline avec un faux fournisseur déterministe, comparent des requêtes de référence à Pandas et simulent les erreurs réseau, timeout et quota. Ils ne constituent pas un benchmark de la qualité du modèle sur un grand corpus. Les appels réels et quotas Groq n’ont pas fait partie de la dernière campagne QA documentée.

## Quelles fonctions ne sont pas incluses ?

Ollama/SLM local, agent autonome, export PDF, authentification multi-utilisateur et stockage persistant ne sont pas implémentés dans la version actuelle. Le rapport d’analyse téléchargeable est en Markdown.
