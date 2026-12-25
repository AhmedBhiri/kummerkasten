FROM node:24-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web .
RUN npm run build

FROM python:3.13-slim
WORKDIR /app
RUN pip install --no-cache-dir "uv>=0.9,<1"
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-cache
COPY kummerkasten kummerkasten
COPY data data
COPY --from=web /web/dist web/dist

# The search models are downloaded on the first start and kept in this folder.
ENV HF_HOME=/models PATH=/app/.venv/bin:$PATH
RUN useradd --create-home app && mkdir /models && chown app /models
USER app
VOLUME /models
EXPOSE 8000
CMD ["uvicorn", "--factory", "kummerkasten.api:create_app", "--host", "0.0.0.0", "--port", "8000"]
