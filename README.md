# Task Management API : deux microservices avec authentification

Projet réalisé dans le cadre du module *Architecture Microservices* (CY Tech) avec **FastAPI**.

Le système est composé de deux services indépendants :

| Service | Dossier | Port | Rôle |
| :--- | :--- | :--- | :--- |
| **Service d'authentification** | `auth/` | `8001` | Connecte l'utilisateur avec Google (OAuth 2 + OpenID Connect), puis émet un **JWT signé** |
| **Service de tâches** | `src/` | `8000` | API REST de gestion de tâches. Toutes les routes exigent un JWT valide |

Les deux services ne communiquent jamais directement : **le JWT signé est le seul contrat entre eux**. Le service d'auth le signe avec la clé privée, le service de tâches le vérifie avec la clé publique.

```
Navigateur ──/login──▶ Service d'auth ──redirection──▶ Google (connexion)
                              ◀──/callback (code)────────┘
                       échange du code + vérification de l'ID token Google
                              │
                              ▼ émet un JWT (RS256)
Client ──Authorization: Bearer <JWT>──▶ Service de tâches (vérifie le JWT)
```

## Prérequis

- Python 3.14+ et [`uv`](https://docs.astral.sh/uv/)
- `openssl` (génération des clés)
- Un client OAuth Google de type *Web application* (voir plus bas)

## Installation

### 1. Dépendances

```bash
uv sync
```

### 2. Paire de clés de signature (RS256)

```bash
mkdir -p keys
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out keys/private.pem
openssl pkey -in keys/private.pem -pubout -out keys/public.pem
chmod 600 keys/private.pem
```

`keys/private.pem` est exclue de Git (`.gitignore`) et ne doit jamais être partagée.

### 3. Client OAuth Google

Dans la [Google Cloud Console](https://console.cloud.google.com/), section *Google Auth Platform* :

1. créer un projet et configurer l'écran de consentement (audience *External*, ajouter son adresse en utilisateur de test) ;
2. créer un client OAuth de type **Web application** ;
3. déclarer l'URI de redirection autorisée : `http://localhost:8001/callback`.

### 4. Variables d'environnement

```bash
cp .env-example .env
```

Puis renseigner dans `.env` le `GOOGLE_CLIENT_ID` et le `GOOGLE_CLIENT_SECRET`. Le fichier `.env` est exclu de Git.

| Variable | Défaut | Utilisée par | Description |
| :--- | :--- | :--- | :--- |
| `GOOGLE_CLIENT_ID` | aucun | auth | Identifiant du client OAuth Google |
| `GOOGLE_CLIENT_SECRET` | aucun | auth | Secret du client OAuth Google (**secret**) |
| `GOOGLE_REDIRECT_URI` | aucun | auth | Doit être identique à l'URI déclarée chez Google |
| `JWT_PRIVATE_KEY_PATH` | `keys/private.pem` | auth | Clé privée servant à signer les JWT |
| `JWT_PUBLIC_KEY_PATH` | `keys/public.pem` | tâches | Clé publique servant à vérifier les JWT |
| `JWT_ISSUER` | `auth-service` | les deux | Valeur du claim `iss` émise et attendue |
| `JWT_AUDIENCE` | `task-api` | les deux | Valeur du claim `aud` émise et attendue |
| `PORT`, `APP_ENV` | `8000`, aucun | Docker | Héritées du TD précédent, pas lues par le code Python |

## Lancement

Les deux services tournent en même temps, dans deux terminaux, depuis la racine du projet :

```bash
# Terminal 1 : service de tâches
uv run fastapi dev src/main.py --port 8000

# Terminal 2 : service d'authentification
uv run --env-file .env fastapi dev auth/main.py --port 8001
```

Documentation interactive : `http://localhost:8000/docs` et `http://localhost:8001/docs`.

## Utilisation

1. Ouvrir `http://localhost:8001/login` dans un navigateur et se connecter avec Google.
2. Le service d'auth renvoie `{"token": "eyJ..."}`.
3. Appeler le service de tâches avec ce jeton :

```bash
TOKEN="eyJ..."

# Créer une tâche
curl -i -X POST http://localhost:8000/tasks \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"description": "Préparer la base de données"}'

# Lister ses tâches
curl -s http://localhost:8000/tasks -H "Authorization: Bearer $TOKEN"
```

Le jeton expire au bout de **15 minutes** : il suffit alors de repasser par `/login`.

## Endpoints

### Service d'authentification (port 8001)

| Méthode | Route | Description |
| :--- | :--- | :--- |
| `GET` | `/login` | Redirige vers Google (`302`) avec `state` et PKCE |
| `GET` | `/callback` | Reçoit le code de Google, l'échange, vérifie l'ID token et renvoie `{"token": ...}`. `400` si le `state` est inconnu ou déjà utilisé |

### Service de tâches (port 8000)

Toutes les routes exigent l'en-tête `Authorization: Bearer <JWT>`, sinon `401`. Chaque utilisateur ne voit et ne modifie que **ses propres tâches**.

| Méthode | Route | Description |
| :--- | :--- | :--- |
| `GET` | `/tasks` | Lister ses tâches |
| `POST` | `/tasks` | Créer une tâche (`201`) |
| `GET` | `/tasks/{id}` | Récupérer une tâche (`200` / `404`) |
| `PUT` | `/tasks/{id}` | Remplacer une tâche (`200` / `404` / `409`) |
| `PATCH` | `/tasks/{id}` | Modifier partiellement une tâche (`200` / `404` / `409`) |
| `DELETE` | `/tasks/{id}` | Supprimer une tâche (`204` / `404`) |

Le contrat du TD précédent est décrit dans [`openapi.yaml`](./openapi.yaml).

## Choix de conception

### Signature des jetons : RS256 (asymétrique)

La clé privée n'existe que dans le service d'authentification, seul autorisé à émettre des jetons. Le service de tâches ne détient que la clé publique : il peut **vérifier** un jeton mais pas en **fabriquer**, donc sa compromission ne permet pas d'usurper un utilisateur. Un secret partagé (HS256) aurait donné ce pouvoir à chaque service vérificateur.

### Contenu du JWT

| Claim | Valeur | Rôle |
| :--- | :--- | :--- |
| `iss` | `auth-service` | qui a émis le jeton |
| `sub` | identifiant Google de l'utilisateur | de qui parle le jeton |
| `aud` | `task-api` | à quel service il est destiné |
| `iat` / `exp` | émission / émission + 15 min | durée de validité courte |

Le jeton est signé, **pas chiffré** : il ne contient aucune donnée confidentielle.

### Vérification dans le service de tâches

Une dépendance FastAPI (`src/security.py`), appliquée à toute l'application, vérifie pour chaque requête :

1. la présence de l'en-tête `Authorization: Bearer` ;
2. l'algorithme, limité à `RS256` (la liste est fixée par le service, jamais lue dans le jeton) ;
3. la signature, avec la clé publique ;
4. `exp`, `iss` et `aud`.

Tout échec renvoie `401` avec l'en-tête `WWW-Authenticate: Bearer`.

### Connexion Google

Le service d'auth est un **client OAuth 2** de Google, avec le flux *authorization code* :

- `state` aléatoire et à usage unique, contre le CSRF ;
- **PKCE** (`S256`) : le `code_verifier` ne quitte jamais le service avant l'échange du code ;
- échange du code sur le canal arrière, authentifié avec le `client_secret` ;
- vérification de l'ID token Google (signature via le JWKS de Google, `aud` = notre `client_id`, `iss` = Google, `exp`).

Le service ne stocke aucun mot de passe : l'identité est déléguée à Google. L'utilisateur est identifié par son `sub` Google, identifiant stable, et non par son e-mail, qui peut changer.

### Propriétaire des tâches

Le champ `owner_id` n'est pas accepté dans le corps des requêtes : il est toujours rempli à partir du `sub` du JWT, seule information de la requête que le client ne peut pas falsifier. Un client ne peut donc pas créer ou s'attribuer une tâche au nom d'un autre utilisateur.

### Accès à la tâche d'un autre utilisateur : 404

Une tâche qui appartient à quelqu'un d'autre est traitée comme inexistante. Un `403` révélerait qu'une tâche existe à cet identifiant ; avec un `404`, l'appelant ne peut pas distinguer une tâche d'autrui d'une tâche inexistante.

## Tests manuels

Le script `scripts/make_token.py` signe un JWT avec la clé privée, comme le ferait le service d'auth. Il sert uniquement aux tests, notamment pour simuler plusieurs utilisateurs sans compte Google :

```bash
ANA=$(uv run python scripts/make_token.py ana)
TOM=$(uv run python scripts/make_token.py tom)
```

| Cas testé | Résultat attendu |
| :--- | :--- |
| Requête sans jeton | `401` « token is missing » |
| Jeton mal formé | `401` |
| Payload modifié (payload de Tom + signature d'Ana) | `401` « Signature verification failed » |
| `aud` différent | `401` « Audience doesn't match » |
| `iss` différent | `401` « Invalid issuer » |
| Jeton expiré | `401` « Signature has expired » |
| Jeton valide | `200` |
| Tom liste les tâches | il ne voit pas celles d'Ana |
| Tom lit ou supprime une tâche d'Ana | `404`, la tâche n'est pas supprimée |
| Tom crée une tâche avec `"owner_id": "ana"` | la tâche appartient à Tom |
| Rejeu d'une URL `/callback` | `400` « unknown or expired state » |

## Structure du projet

```
├── auth/
│   └── main.py          # service d'authentification (client OAuth Google, émission des JWT)
├── src/
│   ├── main.py          # routes du service de tâches
│   ├── api.py           # modèles et logique des tâches
│   └── security.py      # vérification des JWT
├── scripts/
│   └── make_token.py    # outil de test : fabrique un JWT
├── keys/                # paire de clés RS256 (private.pem non versionnée)
├── .env-example         # variables d'environnement à définir
└── openapi.yaml         # contrat du service de tâches (TD précédent)
```

## Limites connues

- **Stockage en mémoire** : les tâches, les utilisateurs et les connexions en cours sont perdus à chaque redémarrage. Le service d'auth ne peut pas non plus être lancé en plusieurs instances.
- **Docker** : le `Dockerfile` et le `docker-compose.yml` ne décrivent encore que le service de tâches, sans les clés. Le lancement en local avec `uv` est la méthode à utiliser pour l'instant.
- **Distribution de la clé publique** : elle est lue depuis un fichier. Une évolution possible est d'exposer un JWKS dans le service d'auth pour permettre la rotation des clés.
- **Pas de jeton de rafraîchissement** : il faut se reconnecter après 15 minutes.
- **`openapi.yaml`** ne décrit pas encore l'authentification, et certaines fonctionnalités qu'il mentionne (route `/health`, filtres et tri de `GET /tasks`, en-tête `Location`) ne sont pas implémentées.
- **Modèle d'autorisation** : chaque utilisateur n'accède qu'à ses propres tâches ; il n'existe pas encore de rôle (par exemple administrateur).
