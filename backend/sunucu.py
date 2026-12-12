"""Canlı ortam sunucusu: arayüz ve API tek adresten.

- /api/...  → FastAPI uygulaması (backend.main)
- diğer her yol → derlenmiş React arayüzü (frontend/dist); bilinmeyen yollar index.html'e düşer
  (ör. /ilan/12 doğrudan açıldığında React yönlendiricisi devralır).

Çalıştırma (önce `npm run build` ile frontend/dist üretilmeli):
    uvicorn backend.sunucu:app --host 0.0.0.0 --port 8080
"""
from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.main import uygulama_olustur
from ml import config

ARAYUZ_KLASORU = Path(os.getenv("KIRA_ARAYUZ", config.PROJE_KOKU / "frontend" / "dist"))


def sunucu_olustur(arayuz: Path = ARAYUZ_KLASORU, api: FastAPI | None = None) -> FastAPI:
    api = api or uygulama_olustur()

    # Alt uygulamanın yaşam döngüsü (model ve veritabanı yükleme) mount edilince kendiliğinden
    # çalışmaz; ana uygulamanın yaşam döngüsünden başlatılır.
    @asynccontextmanager
    async def yasam_dongusu(_app: FastAPI):
        async with api.router.lifespan_context(api):
            yield

    app = FastAPI(lifespan=yasam_dongusu, docs_url=None, redoc_url=None, openapi_url=None)
    app.mount("/api", api)

    if not (arayuz / "index.html").exists():
        @app.get("/", include_in_schema=False)
        def arayuz_yok():
            return {"hata": f"Arayüz bulunamadı: {arayuz}. Önce frontend klasöründe `npm run build` çalıştırın."}
        return app

    app.mount("/assets", StaticFiles(directory=arayuz / "assets"), name="assets")
    kok = arayuz.resolve()

    @app.get("/{yol:path}", include_in_schema=False)
    def arayuz_dosyasi(yol: str):
        dosya = (kok / yol).resolve()
        if yol and dosya.is_file() and dosya.is_relative_to(kok):
            return FileResponse(dosya)
        return FileResponse(kok / "index.html")

    return app


app = sunucu_olustur()
