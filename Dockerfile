FROM node:22-slim AS frontend
WORKDIR /web
COPY web/package.json web/tsconfig.json web/index.html web/style.css web/build.mjs ./
COPY web/src ./src
RUN npm install && npm run build
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY app ./app
COPY evals ./evals
COPY migrations ./migrations
COPY alembic.ini ./alembic.ini
COPY --from=frontend /web/dist ./web/dist
RUN pip install --no-cache-dir .
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
