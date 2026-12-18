# Concevoir une appli ou un objet connecté responsable : données, sécurité, accessibilité, prototype

Tiré de pages officielles (CNIL, DINUM, Bpifrance Création), lues le 14/12/2026.

## Protéger les données dès la conception (guide RGPD du développeur, CNIL)

- Repérer d'abord les données personnelles traitées : nom, prénom, pseudonyme, date de naissance, photos, enregistrements de voix…
- Protéger la vie privée dès la conception (« privacy by design »), y compris en méthode agile.
- Ne collecter que le strict nécessaire (minimisation) : réfléchir à chaque donnée avant de la demander.
- Chiffrer les échanges : TLS 1.2 ou 1.3 pour tous les sites et pour les échanges des applis mobiles (par exemple avec un certificat Let's Encrypt).
- Un identifiant propre à chaque utilisateur et des règles de mots de passe.
- Chaque bibliothèque ou SDK ajouté augmente la surface d'attaque : n'ajouter que ce qui est utile.
- Prévoir la durée de conservation des données (base active, archivage, suppression).
- Exemple : une appli de covoiturage étudiante n'a pas besoin de la date de naissance complète ; l'adresse e-mail de l'école suffit pour vérifier qu'on est étudiant.

Source : [Guide RGPD du développeur – CNIL](https://www.cnil.fr/fr/guide-rgpd-du-developpeur).

## Rendre son site ou son appli accessible (RGAA, DINUM)

- Le RGAA (référentiel général d'amélioration de l'accessibilité) est édité par la DINUM ; la version 4.1.2 compte 106 critères de contrôle.
- Il a deux parties : les obligations légales (qui est concerné) et la méthode technique (critères et tests).
- Une version 5 est en préparation (prévue fin 2026) : ce n'est pas une raison pour attendre.
- Exemple : dès le prototype, prévoir des textes alternatifs aux images, des contrastes suffisants et une navigation possible au clavier.

Source : [Référentiel général d'amélioration de l'accessibilité (RGAA) – accessibilite.numerique.gouv.fr](https://accessibilite.numerique.gouv.fr/).

## Tester son idée avec un premier prototype (Bpifrance Création, beta.gouv.fr)

- Tester son idée auprès des futurs clients au plus tôt ; la garder secrète est le piège le plus fréquent.
- Mettre une première version simple dans les mains des utilisateurs le plus vite possible, puis l'améliorer avec leurs retours.
- Exemple : avant de coder l'appli complète, montrer une maquette cliquable à 10 utilisateurs de la cible et noter ce qu'ils ne comprennent pas.

Sources : [Tester son idée de création d'entreprise – Bpifrance Création](https://bpifrance-creation.fr/encyclopedie/trouver-proteger-tester-son-idee/verifiertester-son-idee/tester-son-idee-creation) ; [Découvrir le programme – beta.gouv.fr](https://beta.gouv.fr/approche/).
