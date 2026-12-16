"""Backend ayarları. Ortam değişkenleriyle değiştirilebilir (testler geçici dosyalar kullanır)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from ml import config


@dataclass(frozen=True)
class Ayarlar:
    veritabani: Path = Path(os.getenv("KIRA_VERITABANI", config.VERI_KLASORU / "kira.db"))
    model: Path = Path(os.getenv("KIRA_MODEL", config.PROJE_KOKU / "models" / "kira_modeli.joblib"))
    kaynak_veri: Path = Path(os.getenv("KIRA_KAYNAK_VERI", config.SENTETIK_VERI_DOSYASI))
    # Elle derlenen gerçek ilanlar listede "Gerçek ilan" olarak gösterilir. Dosya yoksa atlanır;
    # boş ortam değişkeni (KIRA_GERCEK_VERI="") gerçek ilanları kapatır.
    gercek_veri: Path | None = field(default_factory=lambda: (
        Path(os.getenv("KIRA_GERCEK_VERI", config.GERCEK_VERI_DOSYASI)) if os.getenv("KIRA_GERCEK_VERI", "x") else None))
    izinli_kokenler: list[str] = field(default_factory=lambda: os.getenv(
        "KIRA_CORS", "http://localhost:5173,http://127.0.0.1:5173").split(","))

    @property
    def model_bilgi(self) -> Path:
        return self.model.with_name(f"{self.model.stem}_bilgi.json")
