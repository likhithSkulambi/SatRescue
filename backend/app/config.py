"""Core physical constants, educational thresholds, and application settings."""

from pathlib import Path
from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    APP_TITLE: str = "SatRescue – Satellite-Phone Emergency Network API"
    APP_VERSION: str = "1.0.0"
    DATABASE_URL: str = f"sqlite:///{(DATA_DIR / 'satrescue.db').as_posix()}"
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ]
    # Educational classification thresholds (dB)
    MARGIN_EXCELLENT_DB: float = 10.0
    MARGIN_GOOD_DB: float = 3.0
    MARGIN_MARGINAL_DB: float = 0.0
    # Security / privacy controls for local academic prototype
    ALLOW_SENSITIVE_CSV_EXPORT: bool = True
    MASK_EXPORT_IDENTIFIERS: bool = True


settings = Settings()

# Fundamental Physical Constants (SI / ITU-R P.525)
EARTH_RADIUS_KM: float = 6371.0
SPEED_OF_LIGHT_M_S: float = 299_792_458.0
BOLTZMANN_K_J_K: float = 1.380649e-23
EARTH_MU_KM3_S2: float = 398_600.4418
EARTH_ROTATION_RAD_S: float = 7.2921159e-5
