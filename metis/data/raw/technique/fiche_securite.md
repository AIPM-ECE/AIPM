# Sécurité informatique de base d'un projet

Recommandations de l'ANSSI, l'agence nationale de la sécurité des systèmes d'information (guides lus le 13/12/2026).

## Les règles d'hygiène informatique

- Connaître son système : liste à jour du matériel, des logiciels et des comptes, surtout les comptes administrateurs.
- Mettre à jour régulièrement les logiciels et les objets connectés.
- Un compte par personne (pas de compte partagé) et des mots de passe solides ; ne jamais laisser le mot de passe par défaut d'un objet connecté.
- Bloquer par défaut tout ce qui n'est pas nécessaire sur le réseau et n'ouvrir que les services utiles.
- En cas d'attaque : débrancher la machine du réseau sans l'éteindre, et prévenir.

Source : [Guide d'hygiène informatique – ANSSI](https://messervices.cyber.gouv.fr/documents-guides/guide_hygiene_informatique_anssi.pdf).

## Pour une petite structure (TPE/PME, projet étudiant)

- Faire des sauvegardes régulières, dont une copie hors ligne.
- Verrouiller automatiquement les postes après quelques minutes d'inactivité.
- Utiliser un accès chiffré (VPN) pour travailler à distance sur les serveurs.
- Exemple pour un prototype : clés d'API dans un fichier de configuration jamais publié sur GitHub, échanges chiffrés (HTTPS, MQTT sur TLS).

Source : [La cybersécurité pour les TPE/PME en 13 questions – ANSSI](https://messervices.cyber.gouv.fr/documents-guides/20241212_np_anssi_guide_tpe-pme_v2.pdf).
