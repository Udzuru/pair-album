from fastapi_sso.sso.yandex import YandexSSO

from app.config import settings


def get_yandex_sso() -> YandexSSO:
    return YandexSSO(
        client_id=settings.oauth_yandex_client_id,
        client_secret=settings.oauth_yandex_client_secret,
        redirect_uri=settings.oauth_yandex_redirect_uri,
        allow_insecure_http=(settings.env == "dev"),
    )
