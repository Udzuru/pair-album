from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Pair Album"
    env: str = "dev"
    base_url: str = "http://localhost:8000"

    secret_key: str = "dev-secret-key-change-me-in-prod-min-32-chars"
    token_ttl_hours: int = 168
    pbkdf2_iterations: int = 200_000

    database_url: str = "sqlite+aiosqlite:///./album.db"

    upload_dir: str = "static/uploads"
    max_upload_bytes: int = 10 * 1024 * 1024

    legal_entity: str = "ИП Иванов Иван Иванович"
    legal_inn: str = "000000000000"
    legal_email: str = "support@pair-album.ru"
    pro_price_rub: int = 225

    oauth_yandex_client_id: str = ""
    oauth_yandex_client_secret: str = ""
    oauth_yandex_redirect_uri: str = "http://localhost:8000/api/v1/auth/oauth/yandex/callback"

    # ЮKassa
    yookassa_shop_id: str = ""
    yookassa_secret_key: str = ""
    yookassa_return_url: str = "http://localhost:8000/billing/success"


settings = Settings()
