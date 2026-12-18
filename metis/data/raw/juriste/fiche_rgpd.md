# RGPD : les données personnelles dans un projet

Information générale tirée du site de la CNIL (lu le 13/12/2026). À faire valider par un juriste. Le RGPD s'applique dès qu'un projet collecte des données sur des personnes : nom, e-mail, localisation, données de santé, mesures d'un objet connecté lié à une personne…

## Par où commencer

La CNIL conseille un plan d'action, avec ces chantiers :
- tenir un registre des traitements (quelles données, pourquoi, combien de temps) ;
- choisir une base légale pour chaque traitement ;
- fixer une durée de conservation ;
- sécuriser les données ;
- informer les personnes ;
- savoir répondre aux demandes (accès, suppression…).
- Exemple : une appli de covoiturage étudiante note dans son registre « e-mail et trajets des utilisateurs, pour organiser les trajets, conservés jusqu'à la suppression du compte ».

Source : [RGPD : par où commencer ? – CNIL](https://www.cnil.fr/fr/rgpd-par-ou-commencer).

## Choisir une base légale

- Tout traitement doit reposer sur une base légale prévue par le RGPD, choisie avant de commencer.
- Consentement : la personne accepte, librement et clairement (ex. : recevoir une newsletter).
- Contrat : seulement pour ce qui est vraiment nécessaire au service ; le mentionner dans les conditions ne suffit pas.
- Obligation légale, mission d'intérêt public, intérêt légitime (à mettre en balance avec les droits des personnes).
- Exemple : l'adresse de livraison d'un client repose sur le contrat ; l'envoi de publicités sur le consentement.

Source : [Les bases légales – CNIL](https://www.cnil.fr/fr/les-bases-legales).

## Bonnes pratiques pour un prototype

- Ne collecter que les données utiles (minimisation) ; utiliser des données fictives pour les tests.
- Protéger les accès (mots de passe, comptes nominatifs) et chiffrer les échanges.
- Données de santé (bracelet, capteur médical) : données sensibles, règles renforcées ; en parler tôt à un juriste.

Sources : [RGPD : par où commencer ? – CNIL](https://www.cnil.fr/fr/rgpd-par-ou-commencer) ; [Les bases légales – CNIL](https://www.cnil.fr/fr/les-bases-legales).
