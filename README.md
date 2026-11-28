# Task Management API

Service REST de gestion de tâches développé avec **FastAPI** dans le cadre du module *Architecture Microservices*.

## Prérequis

- **Option 1 (Recommandée) :** Docker & Docker Compose
- **Option 2 (Locale) :** Python 3.12+ et [`uv`](https://docs.astral.sh/uv/)

## Lancement rapide

### Avec Docker (1 commande)

```bash
docker compose up --build
```

L'API est accessible sur `http://localhost:8000` et la documentation interactive Swagger sur `http://localhost:8000/docs`.

### En local avec `uv`

```bash
uv sync
uv run fastapi dev src/main.py
```

## Configuration

Les variables d'environnement disponibles sont documentées dans `.env-example` :

| Variable | Défaut | Description |
| :--- | :--- | :--- |
| `PORT` | `8000` | Port d'écoute du serveur HTTP |
| `APP_ENV` | `development` | Environnement d'exécution |

## Endpoints disponibles

Le contrat complet est décrit dans [`openapi.yaml`](./openapi.yaml).

- `GET /health` : Sonde de santé du service (`200 OK`)
- `GET /tasks` : Lister les tâches (filtres : `?is_done=true|false`, tri : `?sort=creation_date|-creation_date`)
- `POST /tasks` : Créer une tâche (`201 Created` + header `Location`)
- `GET /tasks/{id}` : Récupérer une tâche (`200 OK` / `404 Not Found`)
- `PUT /tasks/{id}` : Remplacer une tâche (`200 OK` / `404` / `409 Conflict`)
- `PATCH /tasks/{id}` : Modifier partiellement une tâche (`200 OK` / `404` / `409 Conflict`)
- `DELETE /tasks/{id}` : Supprimer une tâche (`204 No Content` / `404`)

## Exemples de tests avec `curl`

```bash
# 1. Créer une tâche
curl -i -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{"description": "Préparer la base de données"}'

# 2. Lister uniquement les tâches non terminées
curl -s "http://localhost:8000/tasks?is_done=false"

# 3. Marquer une tâche comme terminée (remplacer <ID>)
curl -i -X PATCH http://localhost:8000/tasks/<ID> \
  -H "Content-Type: application/json" \
  -d '{"is_done": true}'

# 4. Supprimer une tâche
curl -i -X DELETE http://localhost:8000/tasks/<ID>
```