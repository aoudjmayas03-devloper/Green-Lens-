from functools import lru_cache

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration lue depuis l'environnement (.env côté serveur uniquement).

    Les secrets sont des SecretStr : ils ne s'affichent pas dans les logs/repr.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    database_url: SecretStr
    secret_key: SecretStr
    cors_origins: str = ""

    # OTP / sessions / anti-bruteforce (valeurs du guide : 5 min, 5 tentatives)
    otp_ttl_seconds: int = 300
    otp_max_attempts: int = 5
    session_ttl_days: int = 14
    login_max_failures: int = 5
    lockout_minutes: int = 15

    # SMTP générique (n'importe quel fournisseur) — secrets côté serveur uniquement
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: SecretStr = SecretStr("")
    smtp_from: str = ""

    # Moteur de reconnaissance botanique — clés côté serveur uniquement
    plantnet_api_key: SecretStr = SecretStr("")
    plantnet_project: str = "all"
    plantnet_base_url: str = "https://my-api.plantnet.org"
    ident_timeout_seconds: int = 20
    ident_daily_cap: int = 450
    ident_high: float = 0.7
    ident_medium: float = 0.4

    # Deuxième avis visuel Meta Llama 3.2 Vision via Cloudflare Workers AI.
    # L'intégration reste inactive tant que les identifiants et l'accord de licence ne sont pas configurés.
    cloudflare_account_id: str = ""
    cloudflare_api_token: SecretStr = SecretStr("")
    llama_vision_enabled: bool = False
    llama_license_accepted: bool = False
    llama_vision_model: str = "@cf/meta/llama-3.2-11b-vision-instruct"
    llama_timeout_seconds: int = 40

    max_image_bytes: int = 8_000_000
    max_images: int = 5
    upload_dir: str = "./uploads"

    # Connexion Google (identifiant client public, créé gratuitement dans Google Cloud Console)
    google_client_id: str = ""

    @field_validator("secret_key")
    @classmethod
    def _secret_long_enough(cls, v: SecretStr) -> SecretStr:
        if len(v.get_secret_value()) < 32:
            raise ValueError("SECRET_KEY doit contenir au moins 32 caractères")
        return v

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def llama_vision_configured(self) -> bool:
        return bool(
            self.llama_vision_enabled
            and self.llama_license_accepted
            and self.cloudflare_account_id.strip()
            and self.cloudflare_api_token.get_secret_value()
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
