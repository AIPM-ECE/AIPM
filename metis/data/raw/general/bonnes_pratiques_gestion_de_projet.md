# Bonnes pratiques générales de gestion de projet

Ce document résume des pratiques reconnues de gestion de projet (inspirées des grands référentiels comme le PMBOK, PRINCE2 et Scrum). Il s'agit de conseils GÉNÉRAUX : ils ne remplacent pas les règles et modèles propres à l'école.

## Objectifs SMART
Un objectif de projet doit être SMART : Spécifique, Mesurable, Atteignable, Réaliste et Temporellement défini. Exemple : « atteindre 85 % de bonnes réponses sur 40 questions de test avant le 12 février » plutôt que « avoir un bon chatbot ».

## Le triangle des contraintes
Tout projet équilibre trois contraintes principales : le périmètre (scope), les délais (schedule) et les coûts (budget), avec la qualité au centre. Modifier l'une a un impact sur les autres : ajouter des fonctionnalités demande plus de temps ou de ressources.

## Périmètre et découpage du travail (WBS)
Le WBS (Work Breakdown Structure, ou organigramme des tâches) découpe le projet en livrables puis en lots de travail plus petits. Règles pratiques : partir des livrables, découper jusqu'à des lots de travail estimables (idéalement 8 à 40 heures), appliquer la règle des 100 % (le WBS couvre tout le travail, et rien que le travail du projet), et donner un responsable à chaque lot. Le périmètre doit aussi préciser ce qui est EXCLU du projet.

## Planification : jalons, dépendances et chemin critique
Un jalon (milestone) est un point de contrôle sans durée, par exemple « prototype validé ». Les tâches sont reliées par des dépendances (fin-début le plus souvent). Le chemin critique est la plus longue suite de tâches dépendantes : tout retard sur ce chemin retarde la fin du projet. Un diagramme de Gantt permet de visualiser le planning. Prévoir une marge (buffer) avant les échéances importantes.

## Estimation des charges
Méthodes courantes : estimation par analogie (projets similaires), estimation à trois points (optimiste, probable, pessimiste ; moyenne PERT = (O + 4P + Pe) / 6), et planning poker en Agile. Toujours distinguer la charge (heures de travail) de la durée (temps calendaire).

## Gestion des risques
Un risque est un événement incertain qui, s'il se produit, a un effet sur les objectifs du projet. Le processus : 1) identifier les risques (brainstorming, checklists, retours d'expérience) ; 2) les analyser en estimant probabilité et impact (matrice probabilité x impact) ; 3) planifier une réponse ; 4) suivre les risques dans un registre (risk register) avec un responsable pour chacun.
Réponses aux menaces : ÉVITER (changer le plan pour supprimer le risque), TRANSFÉRER (confier l'impact à un tiers, ex. assurance ou prestataire), ATTÉNUER (réduire probabilité ou impact), ACCEPTER (activement avec une réserve, ou passivement), et ESCALADER si le risque dépasse l'autorité de l'équipe.
Réponses aux opportunités : EXPLOITER, PARTAGER, AMÉLIORER, ACCEPTER.

## Parties prenantes
Les parties prenantes (stakeholders) sont toutes les personnes ou organisations concernées par le projet : sponsor, équipe, utilisateurs, superviseurs. On les identifie puis on les classe selon leur pouvoir et leur intérêt (matrice pouvoir/intérêt) afin de décider comment les impliquer : gérer étroitement, tenir satisfaits, tenir informés ou surveiller.

## Matrice RACI
La matrice RACI clarifie les rôles pour chaque tâche ou livrable : R = Réalise (Responsible), A = Approuve et rend des comptes (Accountable, une seule personne par tâche), C = Consulté, I = Informé. Elle évite les oublis et les doublons dans une équipe.

## Plan de communication
Le plan de communication précise qui reçoit quelle information, sous quelle forme, à quelle fréquence et par quel canal (réunion hebdomadaire, rapport mensuel au sponsor, messagerie d'équipe). Il est particulièrement utile quand il y a plusieurs parties prenantes (sponsor, superviseur technique, équipe).

## Préparer et animer une réunion efficace
Avant : définir l'objectif, envoyer un ordre du jour (agenda) avec les sujets, la durée et le responsable de chaque point, et les documents à lire. Pendant : commencer à l'heure, désigner un animateur et un secrétaire, respecter le temps, noter les décisions. Après : envoyer un compte rendu (minutes) avec la liste des actions (quoi, qui, pour quand) et fixer la date de la prochaine réunion.

## Suivi et rapport d'avancement
Un rapport d'avancement (status report) présente : l'état global (souvent un code couleur vert/orange/rouge), le travail réalisé depuis le dernier rapport, le travail prévu pour la période suivante, l'avancement par rapport au planning et au budget, les risques et problèmes (issues) ouverts, et les décisions ou aides attendues. Un risque est un événement futur incertain ; un problème (issue) est un événement déjà survenu qu'il faut traiter.

## Gestion des changements
Toute demande de modification du périmètre, du planning ou du budget doit passer par une demande de changement (change request) : description, justification, analyse d'impact (délais, coûts, qualité, risques), puis décision par la personne habilitée (sponsor ou comité). Les changements sont tracés dans un journal des changements (change log). Cela évite la dérive du périmètre (scope creep).

## Méthodes Agile et Scrum
Scrum organise le travail en sprints courts (1 à 4 semaines). Rôles : Product Owner (priorise le backlog), Scrum Master (facilite et lève les obstacles), équipe de développement. Événements : planification de sprint, mêlée quotidienne (daily stand-up), revue de sprint (démonstration) et rétrospective (amélioration). Le backlog produit liste les fonctionnalités sous forme de user stories, par exemple « En tant qu'étudiant, je veux… afin de… ». Un tableau Kanban (À faire / En cours / Terminé) aide à visualiser l'avancement.

## Retour d'expérience (leçons apprises)
En fin de phase ou de projet, l'équipe recense ce qui a bien fonctionné, ce qui a posé problème et ce qu'elle ferait différemment. Ces leçons apprises (lessons learned) sont documentées pour les projets suivants.

## Charte de projet
La charte de projet (project charter) autorise officiellement le projet. Elle contient généralement : le contexte et la justification, les objectifs et critères de succès, le périmètre (inclus/exclu), les principaux livrables, les jalons, le budget estimé, les risques principaux, les parties prenantes, les rôles, et les signatures d'approbation (sponsor, chef de projet).
