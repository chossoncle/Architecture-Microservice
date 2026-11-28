FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim

WORKDIR /app

# 1. Copier uniquement les fichiers de dépendances (cache Docker)
COPY pyproject.toml uv.lock ./

# 2. Installer uniquement les dépendances externes sans builder ton projet
RUN uv sync --frozen --no-dev --no-install-project

# 3. Copier le code source et le contrat OpenAPI
COPY src ./src
COPY openapi.yaml ./

# 4. Exposer le port et lancer FastAPI
EXPOSE 8000
CMD ["uv", "run", "--no-project", "fastapi", "run", "src/main.py", "--host", "0.0.0.0", "--port", "8000"]