# POS Modular: interfaz (React) + API (FastAPI) en un solo contenedor.
# Los datos persistentes (SQLite, imágenes, clave de sesión) van en el volumen montado en /data.

# --- 1. Compilar la interfaz --------------------------------------------------------
FROM node:22-slim AS interfaz
WORKDIR /src
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY index.html vite.config.js ./
COPY public ./public
COPY src ./src
RUN npm run build

# --- 2. Servidor POS ----------------------------------------------------------------------
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    POS_DATABASE_URL=sqlite:////data/pos.db \
    POS_MEDIA_DIR=/data/media \
    POS_SECRET_FILE=/data/.jwt_secret \
    POS_FRONTEND_DIST=/app/dist \
    POS_HOST=0.0.0.0
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY backend/migrations ./migrations
COPY backend/alembic.ini ./
COPY --from=interfaz /src/dist /app/dist
RUN mkdir -p /data
EXPOSE 8000
# Railway entrega el puerto en $PORT.
CMD ["sh", "-c", "POS_PORT=${PORT:-8000} exec python -m app"]
