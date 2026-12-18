# Tests de la version agents


## Méthode
- Questions : `eval/questions_agents.json` (10 par agent + questions mixtes et pièges).
- Routage (rapide, sans Hermes) : `python -m eval.run_eval_agents`
- Réponses complètes : `python -m eval.run_eval_agents --llm`, puis note à la main (0, 1 ou 2) dans `note_humaine`.

## Objectifs pour le 18
| Mesure | Objectif |
|---|---|
| Bon agent | ≥ 80 % |
| Bon sous-agent | ≥ 70 % |
| Alerte quand il faut | 100 % |
| Note moyenne | ≥ 1,3 / 2 |
| Temps de réponse | < 40 s |

## Résultats
| Date | Questions | Bon agent | Bon sous-agent | Note moyenne | Temps moyen |
|---|---|---|---|---|---|
| 11/12 (socle, exemples) | 18 | 18/18 | 18/18 | – | ~15 s (Chef de projet) |
| 11/12 (5 agents, 1er passage) | 60 | 54/60 | 49/60 | – | – |
| 11/12 (après corrections) | 60 | 60/60 | 60/60 | 1,53 / 2 | 14,8 s (médiane 13,5 s, max 37 s) |

Détail du dernier passage (`eval/results/agents_20261211_1346.csv`, réponses de toute l'équipe comme dans l'interface) :
- Alerte : 59/60 correcte. Aucune alerte manquée ; 1 fausse alerte (MKT02, « convaincre le jury » : le mot « jury » déclenche volontairement « À valider »).
- Hors sujet (crêpes, météo) : 2/2 refusés poliment.
- Note de relecture (0 = faux ou inventé, 1 = utile mais imparfait, 2 = bon) : 34 réponses à 2, 24 à 1, 2 à 0. Moyenne par agent : Chef de projet 1,5 ; Technique 1,6 ; Juriste 1,5 ; Marketing 1,5 ; Comptable 1,6 ; mixtes 1,2 ; pièges 1,8. Relecture faite par Claude le 11/12, à confirmer par l'équipe dans la colonne `note_humaine`.

## Erreurs encore observées
- FIN01 : invente un salaire (« 1 500 € par mois ») malgré la consigne.
- MKT08 : invente un persona au lieu d'expliquer la méthode.
- MIX05 : invente un seuil (« plus de 250 données ») pour le DPO.
- Questions mixtes : la 2e réponse est souvent moins précise que la 1re ; quand l'Ingénieur technique répond en premier à une question juridique (JUR07), la réponse utile est la seconde.
- Quelques mots anglais ou fautes (« This, », « fonctionnalities ») : limite du modèle 3B.

## Ce qu'on a amélioré
- 13/12 : agents activables par projet ; testé : Juriste désactivé → service grisé, 13 sous-tâches au lieu de 16, exemple juridique retiré, question juridique redirigée vers le Chef de projet avec un message.
- 13/12 : bureau virtuel (Chef → 4 sous-chefs → 16 sous-agents, bilans de service, synthèse à partir des bilans) ; lancé sur GreenBox : 16/16 sous-tâches, 4 bilans, synthèse, en 3 min ; routage toujours 60/60.
- 13/12 : plusieurs projets en mémoire (« Mes projets ») ; testé : créer un 2e projet, revenir au 1er, son plan est intact ; l'ancien fichier projet.json est repris automatiquement.
- 13/12 : collaboration entre agents (chaque mission lit celles dont elle dépend) ; addition du planning refaite par le code (alerte si elle ne correspond pas à la durée du projet) ; garde-fou des montants resserré (un montant doit figurer en € dans les sources : « 10 € » n'est plus justifié par « 10 étudiants ») ; projet exemple et réponses de secours si Ollama plante (testé en coupant l'accès à Ollama).
- 13/12 : tableau de bord à 10 missions (dont technologies recommandées et méthode de travail, avec 2 nouvelles fiches) : testé sur GreenBox, 10 missions + synthèse en 1 min 45. Synthèse remise en forme par le code (Hermes donnait 10 actions avec doublons) ; liens internet inventés retirés. Limites vues : détails non chiffrés en euros parfois inventés (« réunion de sprint de 4 heures », un sigle d'aide).
- 13/12 : modèle gardé sur la carte graphique (contexte 2048, préchargé) : 10,6 s en moyenne sur les 60 questions (15,3 s avant), 6 à 9 s par agent dans l'appli avec affichage au fil de l'eau ; routage 60/60, alertes 59/60 (MKT02 « jury », voulu).
- 13/12 : montants (€, %) absents des sources remplacés par « à estimer (devis) » ; un 2e agent n'est plus appelé sur « appli » seul.
- 13/12 : mémoire du projet, délégation du Chef de projet aux 4 agents + synthèse, tableau de bord exportable : testé sur un projet fictif (GreenBox), 5 agents + synthèse en moins d'une minute. Limite vue : la somme des durées du planning ne correspond pas toujours à la durée annoncée.
- 11/12 : fiches en français pour le Chef de projet (les modèles de l'école seuls donnaient des réponses recopiées) ; réponses limitées à 600 tokens (de 40–100 s à ~15 s).
- 11/12 : 14 fiches pour les 4 autres agents (sources officielles pour le juridique et les aides) ; mots-clés ajoutés (Arduino, brevet, copier, localisation…) : aiguillage de 54/60 à 60/60.
- 11/12 : règle « aucun chiffre ni organisme absent des extraits » ; le Comptable écrit « à estimer (devis) » au lieu d'inventer des prix ; le Juriste ne recopie plus de faux organismes.
- 11/12 : questions hors sujet détectées par une règle fixe (aucun mot lié à un projet), car Hermes 3B les reconnaissait mal (testé sur 8 questions).

### 13/12/2026 — Sources officielles citées dans les réponses

| Mesure | Avant | Après |
|---|---|---|
| Réponses avec au moins un lien vers une page officielle (60 questions, Hermes 3 3B) | 24/60 | **44/60** |
| Juriste / Comptable | 2/9 · 8/8 | **12/12 · 10/10** |
| Chef de projet / Technique / Marketing | 1/12 · 3/10 · 1/9 | 8/13 · 7/13 · 7/10 |
| Routage agents | 60/60 | 60/60 |
| Alertes correctes | 59/60 | 59/60 |
| Bonne source trouvée (hit@6) | 20/20 | 20/20 |
| Temps moyen | 10,8 s | 10,7 s |

Les 2 questions hors sujet n'ont volontairement pas de source. Les liens sont ajoutés par le code (jamais recopiés par le modèle) : ils sont donc toujours exacts. Fichier : `eval/results/agents_20261213_1556.csv` (non versionné).

### 14/12/2026 — Mémoire de l'utilisateur, outils de calcul, modèle au choix, bot Telegram

| Test | Résultat |
|---|---|
| Calculs comparés aux exemples officiels | Seuil Bpifrance (CA 120 000 €, CV 48 000 €, CF 36 000 €) : 60 000 €, point mort 183e jour ✔ ; cotisations service-public (1 000 € de prestations) : 212 € ✔ |
| Hermes 3B chargé d'expliquer un calcul exact | ✘ Il recalcule faux (« 30 000 ÷ 10 000 = 3 ») ou le contredit (« pas de cotisations à payer ») : pour une question de calcul, c'est donc le code qui répond en entier |
| Déclenchement des outils sur les 84 questions d'évaluation | 2 questions (« planning sur 3 mois », « planning sur 6 mois ») ; pas pour une question de cours ni un projet en retard |
| Repérage des décisions (10 phrases types) | 10/10 : « On a choisi la SASU » retenu, « Quel statut choisir ? » ignoré |
| Appli (navigateur) | Question avec décision → « Retenu pour ce projet », calcul en 0 s avec sources ; ajout et effacement d'une décision dans la barre latérale |
| API compatible OpenAI (Ollama /v1) | Réponse et affichage en direct fonctionnent |
| Bot Telegram sans Telegram (commandes, réponses, mise en forme HTML) | ✔ ; jeton manquant → message clair |
| 60 questions avec Hermes | Routage 60/60, hit@6 20/20, 43/60 avec lien officiel, 0 « aucun document », 10,0 s en moyenne ; alertes 56/60 (alertes en trop selon les montants qu'invente le modèle à chaque essai : variables d'un essai à l'autre, sans lien avec ces changements) |

### 14/12/2026 (suite) — Agent d'accueil, réponses Budget et Rentabilité, mise en forme Telegram

Point de départ (capture Telegram) : « Je faire de l'argent je fais comment » partait au sous-agent Budget à cause du mot « argent ». Hermes y remplissait un tableau de montants inventés, que le garde-fou remplaçait tous par « à estimer (devis) ». Le résultat était illisible, avec des tableaux cassés sur Telegram et « /mois » affiché comme une commande.

| Essai | Résultat |
|---|---|
| Accueil par Hermes (réécrire la question et choisir parmi 16 sujets) | ✘ Format non respecté, réécritures fausses (« We ne devons pas… »), « faire de l'argent » envoyé vers Méthode de travail. Déclenché sur 26 questions claires, il faisait moins bien que les mots-clés (23/26 contre 26/26) et ajoutait 4 s. Abandonné. |
| Accueil en code (déchiffrage SMS, intentions, puis mots-clés) | ✔ 8 questions floues ajoutées au test, toutes bien aiguillées. Routage complet 68/68 (agents et sous-agents), 0 s. |
| Sous-agent Budget : liste de postes « à chiffrer (devis) », sans tableau ni calcul | ✔ Plus de montant inventé dans le test GreenBox. |
| Sous-agent Rentabilité : aucun chiffre ; phrases avec un nombre absent du projet supprimées ; renvoi vers le calcul exact | ✔ « 29 montants retirés » auparavant, réponse lisible désormais (qui paie, pour quoi, ce qu'est le seuil). |
| Lignes avec plusieurs montants retirés (« à estimer × 3 = à estimer ») | Supprimées en entier, listes renumérotées. |
| Telegram | Tableaux convertis en listes, puces « • », plus de faux lien « /mois ». |

### 14/12/2026 (fin) — Sources officielles, nouveaux calculs, réponses validées, PDF, démo, veille

| Test | Résultat |
|---|---|
| 68 questions avec Hermes (avant les changements ci-dessous) | Routage 68/68, 48/68 avec lien officiel (43/60 la veille), 10,5 s en moyenne, alertes 63/68 |
| Nouvelles fiches à partir de pages officielles (TVA, prix de vente, conception responsable CNIL/RGAA, persona et entretiens Bpifrance, démarche beta.gouv) | Indexées (97 sources, 481 extraits) ; chaque question type retrouve sa fiche en premier |
| Recherche avec le thème du sous-agent | « se faire voler l'idée » : fiche propriété intellectuelle au lieu des statuts ; meilleure fiche aussi pour 3 autres questions floues sur 5 ; la réponse ne mélange plus marque et statut |
| Outils total du budget, prix de vente, TVA | Calculs justes (110 € + 10 % = 121 € ; 30 € et 40 % → 42 € ou 50 € ; 40 000 € de prestations → entre les seuils 37 500 € et 41 250 €) ; rien pour une question de cours |
| Réponses validées (👍) | Même question ou reformulation proche (75 %) réutilisée ; « statut à 3 associés » (50 %) et autre projet : non |
| PDF du plan | Généré par Edge en 1,8 s, depuis l'appli aussi |
| Mode démo (navigateur) | Scénario affiché, question TVA : calcul en 0 s avec le lien service-public |
| /lancer sur Telegram (agents simulés) | 16 sous-tâches, 5 messages d'avancement, synthèse |
| Veille des sources | 47/48 pages lues, empreintes identiques à la 2e lecture (pas de fausse alerte) ; raspberrypi.com refuse les robots (403) |
| Routage sans Hermes | 68/68 agents et sous-agents, hit@6 20/20, 0 fausse alerte |

### 14/12/2026 — Décrire son projet en texte libre (page « Mon projet »)

| Test | Résultat |
|---|---|
| 12 descriptions variées (appli coloc, GreenBox, site artisans, IA urgences, SolarTrack, budgets 0 € / 100 € / 500 € / 2 000 € / 15 k€ / 10 000 €) | Champs dits correctement remplis ; un champ non dit reste vide (rien d'inventé) ; « salut » : rien |
| Erreurs corrigées pendant le test | « 500 € » lu comme « 0 € » ; « on a 10 000 € » lu comme une équipe de 10 ; « l'idée » de « juste l'idée pour l'instant » prise pour la description du produit |
| Appli (navigateur), 2 messages | 1er message : nom, idée, type, cible, taille, compétences, durée, budget remplis ; 2e message : compétence ajoutée (pas remplacée) et étape remplie, idée gardée |


### Salutations et demandes d'aide générales

Avant : « bonjour » et « je suis perdu » recevaient la réponse « hors sujet », et « tu peux m'aider ? » partait au Comptable (mot-clé « aide » des aides financières).

| Test | Résultat |
|---|---|
| Salutations, remerciements, « tu peux m'aider ? », « qui es-tu ? » (12 messages) | Présentation de l'équipe avec des exemples de questions, sans alerte |
| « jsuis perdu », « je suis complètement perdu », « on est perdus avec notre projet » | Chef de projet · Cadrage (par où commencer) |
| Salutation suivie d'une vraie question (« bonjour, quel statut choisir ? », « salut je veux trouver des clients ») | Agent habituel (Juriste, Marketing) |
| Vraies questions sur les aides (« Quelles aides existent pour financer mon projet ? ») | Toujours le Comptable |
| « sdfghjk », « j'ai faim » | Toujours « hors sujet » |
| Routage des 68 questions | 68/68 agents et sous-agents |
| Appli (navigateur) : « bonjour » | Message d'accueil affiché |

### Chat « Mon projet » : « Pour qui ? » et « Compétences » sur un projet déjà rempli

Bug vu dans l'appli : sur un projet enregistré avec 6 cibles, « Une appli pour étudiant pour covoiturage » ajoutait « Étudiants » aux 6 cibles au lieu de les remplacer.

| Test (appli, navigateur) | Résultat |
|---|---|
| 1er message « Une appli pour étudiant pour covoiturage » | « Pour qui ? » = Étudiants seulement |
| 2e message « c'est aussi pour les jeunes actifs » | Étudiants + Jeunes actifs (cumul des messages du chat) |
| Champ non cité dans le chat (compétences) | Inchangé |
