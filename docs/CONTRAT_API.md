# Contrat d'API AIPM (v0.3)

Ce contrat permet à chacun d'avancer sans attendre les autres : l'interface (Varèse) et l'intégration Moodle / Boostcamp (Omar) appellent ces routes, le back-end (Elfried) les respecte. Toute modification passe par une pull request qui met ce fichier à jour.

La documentation interactive est générée par FastAPI : lancer l'API puis ouvrir `http://localhost:8000/docs`.

## Routes disponibles

### `GET /health`

Vérifie que l'API répond.

```json
{"statut": "ok"}
```

### `POST /projects`

Crée un espace projet. Corps : `{"nom": "AIPM"}` (1 à 200 caractères, sans `<`, `>` ni retour à la ligne, sinon **422**). Réponse (201) :

```json
{"id": 1, "nom": "AIPM", "phase": "cadrage"}
```

### `GET /projects`

Liste les espaces projet, au même format.

### `POST /projects/{projet_id}/ask`

Pose une question dans un espace projet. `projet_id` est un entier ; un projet inconnu renvoie **404**. Chaque question et sa réponse sont enregistrées de façon anonyme (le rôle, jamais la personne).

Corps :

```json
{"question": "Quels documents faut-il rendre au jalon 2 ?", "role": "chef_de_projet"}
```

La réponse contient aussi `message_id`, à renvoyer à `POST /feedback` pour noter la réponse.

`role` vaut `membre`, `chef_de_projet`, `tuteur` ou `admin` (par défaut `membre`). **Avec un jeton** (`Authorization: Bearer …`), le rôle vient du compte et le champ `role` du corps est ignoré. Sans jeton, il est accepté tant que `AUTH_OBLIGATOIRE=false` ; à `true`, la route répond **401**. En maintenance (réglage du back office), elle répond **503**, sauf pour un admin. Le seuil de confiance peut être changé depuis le back office.

Réponse :

```json
{
  "texte": "Au jalon 2, il faut rendre le Project Plan et le registre des risques [1].",
  "citations": [{"numero": 1, "document": "Syllabus PBP", "section": "Livrables", "page": 3}],
  "confiance": 0.82,
  "etiquette": "Règle ECE",
  "refus": false
}
```

- `etiquette` : `Règle ECE` ou `Bonne pratique générale`, `null` en cas de refus.
- `refus` : `true` quand aucun passage ne dépasse le seuil de confiance. Le texte oriente alors vers le tuteur. L'interface l'affiche autrement qu'une réponse normale.
- `confiance` : meilleur score de similarité, entre 0 et 1. Sous le seuil (0,79 pour l'instant), l'agent refuse.
- `page` : numéro de page pour un PDF, `null` sinon.
- Sans clé DeepSeek (`LLM_API_KEY` vide), `texte` est en **mode démonstration** : il liste les passages trouvés au lieu d'une réponse rédigée. Le format ne change pas.

### `POST /feedback`

Avis sur une réponse, anonyme : `{"message_id": 12, "pouce": -1, "commentaire": "Source fausse"}` (`pouce` vaut `1` ou `-1`, commentaire facultatif, 1000 caractères au plus) → **201**. **404** si le message n'existe pas. Les avis négatifs remontent dans l'espace tuteur et les statistiques du back office.

## Connexion (JWT)

Rôles et libellés affichés : `membre` (Membre), `chef_de_projet` (Chef de projet), `tuteur` (Tuteur / sponsor), `admin` (Admin pédagogique).

| Route | Accès | Rôle |
|---|---|---|
| `POST /auth/login` | public | `{"email", "mot_de_passe"}` → `{"access_token", "token_type": "bearer", "expire_dans", "utilisateur"}` ; **401** « E-mail ou mot de passe incorrect » (même message que le compte existe ou non) ; **429** après 5 échecs sur un compte ou 30 sur une adresse IP en 15 minutes (en-tête `Retry-After`) |
| `GET /auth/entra/config` | public | `{"actif", "tenant_id", "client_id"}` : le bouton « compte ECE » n'apparaît que si `actif` |
| `POST /auth/entra` | public | `{"id_token", "nonce"}` (jeton OpenID de Microsoft) → même réponse que `/auth/login` ; **401** jeton invalide, **403** aucun compte AIPM actif pour cet e-mail, **404** non configuré |
| `GET /auth/me` | connecté | le compte du jeton : `{"id", "nom", "email", "role", "actif", "cree_le", "derniere_connexion"}` |
| `POST /auth/mot-de-passe` | connecté | `{"ancien", "nouveau"}` (10 caractères minimum) → **204** |
| `GET /plateforme` | public | `{"message_accueil", "maintenance"}` pour l'écran de connexion |

Le jeton expire après `JWT_DUREE_MINUTES` (120 par défaut) : l'interface renvoie alors vers la connexion. Un compte désactivé ne peut plus utiliser son jeton. Les mots de passe sont stockés sous forme d'empreinte scrypt, jamais en clair.

Premier admin : au démarrage, l'API le crée depuis `ADMIN_EMAIL` / `ADMIN_MOT_DE_PASSE` (fichiers secrets, Vault en déploiement) s'il n'existe encore aucun admin. Sinon, à la main : `uv run python -m aipm_backend.creer_admin --email … --nom "…"` (mot de passe demandé au clavier).

La connexion ECE ne crée jamais de compte : l'admin crée l'accès avec la même adresse e-mail, puis la personne peut utiliser l'un ou l'autre moyen. La clé de signature `JWT_SECRET` vient de Vault (`aipm/<env>/jwt`) ; en CI, le service `secrets` en génère une.

## Back office (`admin`)

| Route | Rôle |
|---|---|
| `GET /admin/utilisateurs` | liste des comptes |
| `POST /admin/utilisateurs` | `{"nom", "email", "role", "mot_de_passe"}` (provisoire) → **201** ; **409** si l'e-mail existe |
| `PATCH /admin/utilisateurs/{id}` | `{"nom"?, "role"?, "actif"?, "mot_de_passe"?}` ; **409** si cela retire le dernier admin actif ou ses propres droits |
| `GET /admin/statistiques` | comptes par rôle, comptes actifs, projets, questions, refus, avis positifs / négatifs |
| `GET /admin/plateforme`, `PUT /admin/plateforme` | `{"seuil_confiance": 0.3–0.99 ou null, "message_accueil", "maintenance"}` |
| `GET /admin/sources` | sources indexées : titre, type, étiquette, catégorie, version, nombre de passages |

## Espace tuteur / sponsor (`tuteur`, `admin`)

| Route | Rôle |
|---|---|
| `GET /tuteur/questions?refus=&avis_negatif=&limite=` | questions **anonymes** des équipes (projet, rôle, question, confiance, refus, avis négatifs et commentaires) |
| `GET /tuteur/file?vue=refus\|avis\|traitees\|toutes&limite=` | file de travail : refus et avis négatifs **encore à traiter**, questions traitées, ou tout |
| `GET /tuteur/questions/{id}` | détail : question, réponse donnée, citations (avec extrait), confiance, avis, traitement |
| `POST /tuteur/questions/{id}/traiter` | `{"action": "repondu" \| "source_manquante" \| "hors_cadre" \| null, "note"}` ; `repondu` exige la note (réponse publiée dans l'aide, anonyme) ; `null` rouvre la question |

## Tableaux de bord (`tuteur`, `admin`)

`GET /tableau-de-bord` : chiffres **réels**, calculés à la demande ; l'interface les relit toutes les 10 s.
Questions aujourd'hui / 7 jours / total, évolution par rapport à la semaine d'avant, taux de refus,
confiance moyenne des réponses, satisfaction (part des 👍), refus et avis à traiter, série des 14 derniers
jours, questions par heure aujourd'hui, par rôle, sources les plus citées, 8 dernières questions (anonymes).
L'admin reçoit en plus : comptes par rôle, connectés sur 7 jours, projets, sources et passages indexés.

## Sources et aide (tout compte connecté ; sans compte si `AUTH_OBLIGATOIRE=false`)

| Route | Accès | Rôle |
|---|---|---|
| `GET /sources` | lecteur | `{"formats": [".docx", ".pdf", ".txt", ".xlsx"], "sources": [...]}` |
| `GET /sources/{id}` | lecteur | la source et ses passages indexés (section, page, texte) |
| `POST /admin/sources` | admin | multipart : `fichier`, `titre`, `etiquette`, `categorie`. Formats de l'ingestion uniquement, contenu vérifié (signature PDF/ZIP, texte UTF-8), 20 Mo au plus. Indexé tout de suite. **415** format refusé, **409** déjà indexé sous un autre titre, **422** aucun texte lisible |
| `DELETE /admin/sources/{id}` | admin | retire la source et ses passages → **204** |
| `GET /aide/reponses` | lecteur | réponses publiées par les tuteurs : `[{"id", "question", "reponse", "traite_le"}]` |

Les citations de `/ask` contiennent aussi `extrait` (le passage cité, 400 caractères au plus), affiché dans le volet « Sources citées ».

## Espace « Mon projet » (lecteur, comme les sources)

| Route | Rôle |
|---|---|
| `GET /parcours` | `{"regle_depot": "...", "etapes": [...]}` : les 7 étapes du PBP dans l'ordre (`id`, `numero`, `titre`, `objectif`, `livrable`, `echeance`, `modeles`, `criteres`, `sources`, `a_completer`) |
| `GET /parcours/{etape_id}` | une étape (`comprendre`, `vision`, `cadrage`, `specification`, `planification`, `suivi`, `livraison`) ; **404** si inconnue |
| `POST /outils/avancement` | entrée `{"pv", "ev", "ac", "bac"?, "duree_reference"?, "avancement"?}` ; sortie `{"spi", "cpi", "sv", "cv", "eac", "vac", "etc_duree", "delai", "cout", "lecture": [...], "source"}`. Calcul par le code (formules du module 6), aucun appel au modèle. **422** si PV ou AC vaut 0 |

`echeance` est l'heure de Paris affichée sur Boostcamp. `a_completer: true` signale une étape dont les critères de qualité restent à remplir depuis le cours.

## Routes prévues (à préciser ensemble)

| Route | Rôle | Responsable |
|---|---|---|
| `GET /projects/{id}` | Équipe, rôles, phase, artefacts | Elfried |
| `POST /feedback` | Pouce haut ou bas, commentaire | Elfried, Jessica |
| `GET /sources` | Sources indexées, version, date | Elfried |
| `POST /lti/login`, `POST /lti/launch` | Lancement depuis Moodle (LTI 1.3) | Omar |
| `WS /projects/{id}/chat` | Chat en temps réel | Elfried, Varèse |
