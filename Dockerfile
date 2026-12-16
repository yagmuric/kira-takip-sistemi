# Canlı ortam imajı: arayüz derlenir, API ile birlikte tek sunucudan yayınlanır.

# 1) Arayüzü derle
FROM node:22-slim AS arayuz
WORKDIR /uygulama/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# 2) Python sunucusu
FROM python:3.12-slim
WORKDIR /uygulama
ENV PYTHONUNBUFFERED=1 PYTHONIOENCODING=utf-8
COPY requirements-sunucu.txt ./
RUN pip install --no-cache-dir -r requirements-sunucu.txt
COPY backend/ backend/
COPY ml/ ml/
COPY models/ models/
COPY data/reference/ data/reference/
COPY data/processed/sentetik_ilanlar.csv data/processed/
COPY data/raw/gercek_ilanlar.csv data/raw/
COPY --from=arayuz /uygulama/frontend/dist frontend/dist
EXPOSE 8080
CMD ["sh", "-c", "uvicorn backend.sunucu:app --host 0.0.0.0 --port ${PORT:-8080}"]
