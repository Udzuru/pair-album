import os

files = {

"app/config.py": '''from pydantic_settings import BaseSettings, SettingsConfigDict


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

    # Юр. информация для лендинга
    legal_entity: str = "ИП Иванов Иван Иванович"
    legal_inn: str = "000000000000"
    legal_email: str = "support@pair-album.ru"
    pro_price_rub: int = 225


settings = Settings()
''',

"app/pages/__init__.py": "",

"app/pages/router.py": '''from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.config import settings

router = APIRouter(include_in_schema=False)
templates = Jinja2Templates(directory="templates")


def _ctx(request: Request, **extra) -> dict:
    base = {
        "request": request,
        "app_name": settings.app_name,
        "base_url": settings.base_url,
        "legal_entity": settings.legal_entity,
        "legal_inn": settings.legal_inn,
        "legal_email": settings.legal_email,
        "pro_price_rub": settings.pro_price_rub,
        "current_year": 2025,
    }
    base.update(extra)
    return base


@router.get("/", response_class=HTMLResponse)
async def landing(request: Request):
    return templates.TemplateResponse("landing.html", _ctx(request, page="landing"))


@router.get("/app", response_class=HTMLResponse)
async def app_page(request: Request):
    return templates.TemplateResponse("app.html", _ctx(request, page="app"))


@router.get("/pricing", response_class=HTMLResponse)
async def pricing(request: Request):
    return templates.TemplateResponse("pricing.html", _ctx(request, page="pricing"))


@router.get("/privacy", response_class=HTMLResponse)
async def privacy(request: Request):
    return templates.TemplateResponse("privacy.html", _ctx(request, page="privacy"))


@router.get("/terms", response_class=HTMLResponse)
async def terms(request: Request):
    return templates.TemplateResponse("terms.html", _ctx(request, page="terms"))


@router.get("/cookies", response_class=HTMLResponse)
async def cookies(request: Request):
    return templates.TemplateResponse("cookies.html", _ctx(request, page="cookies"))
''',

"app/main.py": '''from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import router as api_router
from app.config import settings
from app.pages.router import router as pages_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.include_router(api_router)
app.include_router(pages_router)  # страницы: /, /app, /privacy, /terms, /cookies, /pricing

app.mount("/static", StaticFiles(directory="static"), name="static")
''',

"templates/base.html": '''<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{% block title %}{{ app_name }}{% endblock %}</title>
  <meta name="description" content="{% block description %}Совместные фото-альбомы для пар и друзей. Редактор в браузере, экспорт в PDF для печати.{% endblock %}" />
  <meta property="og:title" content="{% block og_title %}{{ app_name }}{% endblock %}" />
  <meta property="og:description" content="{% block og_description %}Совместные фото-альбомы для пар и друзей{% endblock %}" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="{{ base_url }}{{ request.url.path }}" />
  <meta property="og:image" content="{{ base_url }}/static/img/og-cover.png" />
  <meta name="twitter:card" content="summary_large_image" />
  <link rel="icon" type="image/svg+xml" href="/static/img/favicon.svg" />
  <link rel="stylesheet" href="/static/css/site.css" />
  {% block head %}{% endblock %}
</head>
<body class="page-{{ page }}">

<header class="site-header">
  <div class="container header-inner">
    <a href="/" class="logo">
      <span class="logo-emoji">📸</span>
      <span class="logo-text">{{ app_name }}</span>
    </a>
    <nav class="main-nav">
      <a href="/#features" class="nav-link">Возможности</a>
      <a href="/pricing" class="nav-link">Тарифы</a>
      <a href="/app" class="nav-link nav-link-cta">Открыть приложение</a>
    </nav>
  </div>
</header>

<main class="site-main">
  {% block content %}{% endblock %}
</main>

<footer class="site-footer">
  <div class="container footer-inner">
    <div class="footer-col">
      <strong>{{ app_name }}</strong>
      <p class="footer-note">Совместные фото-альбомы с друзьями</p>
    </div>
    <div class="footer-col">
      <strong>Документы</strong>
      <a href="/terms">Пользовательское соглашение</a>
      <a href="/privacy">Политика конфиденциальности</a>
      <a href="/cookies">Политика cookies</a>
    </div>
    <div class="footer-col">
      <strong>Реквизиты</strong>
      <p>{{ legal_entity }}</p>
      <p>ИНН: {{ legal_inn }}</p>
      <a href="mailto:{{ legal_email }}">{{ legal_email }}</a>
    </div>
  </div>
  <div class="container footer-bottom">
    <span>© {{ current_year }} {{ app_name }}</span>
    <span>Все права защищены</span>
  </div>
</footer>

<div id="cookie-banner" class="cookie-banner hidden">
  <div class="cookie-content">
    <span>Мы используем cookies для работы сервиса. Подробнее — <a href="/cookies">в Политике cookies</a>.</span>
    <button id="cookie-accept" class="btn primary small">Принять</button>
  </div>
</div>

<script src="/static/js/site.js" defer></script>
{% block scripts %}{% endblock %}
</body>
</html>
''',

"templates/landing.html": '''{% extends "base.html" %}
{% block title %}{{ app_name }} — совместные фото-альбомы для пар и друзей{% endblock %}

{% block content %}

<section class="hero">
  <div class="container hero-inner">
    <div class="hero-text">
      <h1>Создавайте совместные фото-альбомы.<br>Печатайте на память.</h1>
      <p class="hero-sub">
        Редактор в браузере: собирайте альбом с друзьями в реальном времени,
        добавляйте фото, стикеры и подписи. На выходе — PDF формата A4, готовый к печати.
      </p>
      <div class="hero-cta">
        <a href="/app" class="btn primary large">Начать бесплатно</a>
        <a href="/pricing" class="btn secondary large">Тарифы</a>
      </div>
      <p class="hero-note">Бесплатно — 1 альбом. Pro — безлимит за {{ pro_price_rub }} ₽/мес.</p>
    </div>
    <div class="hero-preview">
      <div class="preview-frame">
        <div class="preview-page">
          <div class="preview-photo">📸</div>
          <div class="preview-sticker">❤️</div>
          <div class="preview-caption">Наше лето ✨</div>
        </div>
      </div>
    </div>
  </div>
</section>

<section id="features" class="features">
  <div class="container">
    <h2 class="section-title">Что умеет {{ app_name }}</h2>
    <div class="features-grid">
      <div class="feature-card">
        <div class="feature-icon">👥</div>
        <h3>Совместное редактирование</h3>
        <p>Пригласите друзей по нику или ID. Все изменения синхронизируются автоматически.</p>
      </div>
      <div class="feature-card">
        <div class="feature-icon">🖼️</div>
        <h3>Редактор в браузере</h3>
        <p>Загружайте фото, добавляйте текст, стикеры и рамки. Работает на телефоне и компьютере.</p>
      </div>
      <div class="feature-card">
        <div class="feature-icon">📄</div>
        <h3>Экспорт в PDF</h3>
        <p>Готовый файл A4 — отдайте в типографию или распечатайте дома. Без водяных знаков.</p>
      </div>
      <div class="feature-card">
        <div class="feature-icon">🔒</div>
        <h3>Приватность</h3>
        <p>Ваши фото видны только участникам альбома. Мы не публикуем их и не передаём третьим лицам.</p>
      </div>
    </div>
  </div>
</section>

<section class="trust">
  <div class="container">
    <h2 class="section-title">Почему нам можно доверять</h2>
    <div class="trust-grid">
      <div class="trust-card">
        <h3>📜 Официальные документы</h3>
        <p>Работаем как ИП. Есть <a href="/terms">Пользовательское соглашение</a> и <a href="/privacy">Политика конфиденциальности</a>.</p>
      </div>
      <div class="trust-card">
        <h3>🔐 Данные защищены</h3>
        <p>Пароли хранятся в виде хешей. Передача данных — по HTTPS. Доступ к альбомам — только у участников.</p>
      </div>
      <div class="trust-card">
        <h3>💳 Прозрачная оплата</h3>
        <p>Платежи через ЮKassa. Подписку можно отменить в любой момент — без штрафов и скрытых условий.</p>
      </div>
      <div class="trust-card">
        <h3>📬 Поддержка</h3>
        <p>Пишите на <a href="mailto:{{ legal_email }}">{{ legal_email }}</a>. Отвечаем в течение 72 часов (Pro — 24 часа).</p>
      </div>
    </div>
  </div>
</section>

<section class="cta-section">
  <div class="container cta-inner">
    <h2>Готовы собрать первый альбом?</h2>
    <p>Бесплатно — без карты и без обязательств.</p>
    <a href="/app" class="btn primary large">Открыть приложение</a>
  </div>
</section>

{% endblock %}
''',

"templates/pricing.html": '''{% extends "base.html" %}
{% block title %}Тарифы — {{ app_name }}{% endblock %}

{% block content %}
<section class="page-section">
  <div class="container">
    <h1>Тарифы</h1>
    <p class="lead">Начните бесплатно. Перейдите на Pro, когда понадобится больше альбомов и премиум-стикеров.</p>

    <div class="pricing-grid">
      <div class="pricing-card">
        <h3>Free</h3>
        <div class="price">0 ₽<span>/мес</span></div>
        <ul class="features-list">
          <li>✅ 1 альбом</li>
          <li>✅ До 10 страниц</li>
          <li>✅ Базовые стикеры</li>
          <li>✅ Загрузка фото до 5 МБ</li>
          <li>✅ Экспорт в PDF</li>
          <li>✅ Поддержка по email (72 ч)</li>
        </ul>
        <a href="/app" class="btn secondary large">Начать бесплатно</a>
      </div>

      <div class="pricing-card featured">
        <div class="badge-pro">Pro</div>
        <h3>Pro</h3>
        <div class="price">{{ pro_price_rub }} ₽<span>/мес</span></div>
        <ul class="features-list">
          <li>✅ Безлимит альбомов</li>
          <li>✅ Безлимит страниц</li>
          <li>✅ Все стикеры + премиум</li>
          <li>✅ Загрузка фото до 10 МБ</li>
          <li>✅ Приоритетная поддержка (24 ч)</li>
          <li>✅ Всё из Free</li>
        </ul>
        <a href="/app" class="btn primary large">Оформить Pro</a>
        <p class="hint-small">Оплата через ЮKassa. Отмена в любой момент.</p>
      </div>
    </div>

    <div class="faq">
      <h2>Частые вопросы</h2>
      <details>
        <summary>Можно ли отменить подписку?</summary>
        <p>Да, в любой момент в настройках аккаунта. Подписка останется активной до конца оплаченного периода.</p>
      </details>
      <details>
        <summary>Какие способы оплаты?</summary>
        <p>Банковские карты, СБП, ЮMoney и другие способы через ЮKassa.</p>
      </details>
      <details>
        <summary>Что будет с моими альбомами, если отменить Pro?</summary>
        <p>Все альбомы останутся, но часть функций станет недоступна, если превышен лимит Free (например, более 1 альбома). Данные не удаляются.</p>
      </details>
      <details>
        <summary>Есть ли возврат средств?</summary>
        <p>В соответствии с <a href="/terms">Пользовательским соглашением</a>, возврат возможен в течение 14 дней, если функционал не использовался.</p>
      </details>
    </div>
  </div>
</section>
{% endblock %}
''',

"templates/privacy.html": '''{% extends "base.html" %}
{% block title %}Политика конфиденциальности — {{ app_name }}{% endblock %}

{% block content %}
<section class="page-section">
  <div class="container legal">
    <h1>Политика конфиденциальности</h1>
    <p class="legal-meta">Редакция от 01.01.2025 · {{ legal_entity }}</p>

    <h2>1. Общие положения</h2>
    <p>
      Настоящая Политика конфиденциальности (далее — «Политика») определяет порядок
      обработки персональных данных пользователей сервиса {{ app_name }}
      (далее — «Сервис»). Оператор — {{ legal_entity }}, ИНН {{ legal_inn }}
      (далее — «Оператор»).
    </p>

    <h2>2. Какие данные мы собираем</h2>
    <ul>
      <li><strong>При регистрации:</strong> никнейм, пароль (в виде хеша), email (при OAuth)</li>
      <li><strong>При использовании:</strong> IP-адрес, тип устройства и браузера, действия в Сервисе</li>
      <li><strong>Загружаемый контент:</strong> фотографии и другие файлы, которые вы добавляете в альбомы</li>
      <li><strong>При оплате:</strong> не храним данные карт — их обрабатывает ЮKassa</li>
    </ul>

    <h2>3. Зачем мы собираем данные</h2>
    <ul>
      <li>Предоставление функционала Сервиса (создание и редактирование альбомов)</li>
      <li>Аутентификация и защита аккаунта</li>
      <li>Обработка платежей и управление подпиской</li>
      <li>Улучшение Сервиса, анализ ошибок</li>
      <li>Ответы на обращения в поддержку</li>
    </ul>

    <h2>4. Кто видит ваши данные</h2>
    <p>
      <strong>Фотографии и содержимое альбомов видны только вам и участникам альбома.</strong>
      Мы не публикуем их публично и не передаём третьим лицам, кроме случаев,
      предусмотренных законодательством РФ.
    </p>
    <p>Мы не продаём и не передаём персональные данные третьим лицам в маркетинговых целях.</p>

    <h2>5. Хранение и защита</h2>
    <p>
      Данные хранятся на серверах на территории РФ. Пароли хранятся в виде хешей
      (PBKDF2-HMAC-SHA256). Передача данных — по HTTPS. Доступ к данным
      ограничен сотрудниками, которым он необходим для работы.
    </p>

    <h2>6. Ваши права</h2>
    <p>Вы имеете право:</p>
    <ul>
      <li>Запросить доступ к своим персональным данным</li>
      <li>Исправить неточные данные</li>
      <li>Удалить аккаунт и все связанные данные</li>
      <li>Отозвать согласие на обработку персональных данных</li>
    </ul>
    <p>Для реализации этих прав — пишите на <a href="mailto:{{ legal_email }}">{{ legal_email }}</a>.</p>

    <h2>7. Cookies</h2>
    <p>
      Мы используем cookies для аутентификации и аналитики. Подробнее — в
      <a href="/cookies">Политике cookies</a>.
    </p>

    <h2>8. Изменения в Политике</h2>
    <p>
      Мы можем обновлять Политику. Актуальная версия всегда доступна по адресу
      /privacy. Продолжая пользоваться Сервисом после изменений, вы принимаете
      новую редакцию.
    </p>

    <h2>9. Контакты</h2>
    <p>
      {{ legal_entity }}<br>
      ИНН: {{ legal_inn }}<br>
      Email: <a href="mailto:{{ legal_email }}">{{ legal_email }}</a>
    </p>

    <p class="legal-disclaimer">
      ⚠️ Это шаблон. Перед публикацией замените реквизиты и адаптируйте текст
      под вашу реальную деятельность. При необходимости проконсультируйтесь с юристом.
    </p>
  </div>
</section>
{% endblock %}
''',

"templates/terms.html": '''{% extends "base.html" %}
{% block title %}Пользовательское соглашение — {{ app_name }}{% endblock %}

{% block content %}
<section class="page-section">
  <div class="container legal">
    <h1>Пользовательское соглашение</h1>
    <p class="legal-meta">Редакция от 01.01.2025 · {{ legal_entity }}</p>

    <h2>1. Общие положения</h2>
    <p>
      Настоящее Пользовательское соглашение (далее — «Соглашение») регулирует
      отношения между {{ legal_entity }}, ИНН {{ legal_inn }} (далее — «Оператор»)
      и пользователем Сервиса {{ app_name }} (далее — «Пользователь»).
    </p>
    <p>
      Регистрируясь в Сервисе, Пользователь соглашается с условиями Соглашения
      и подтверждает дееспособность в соответствии с законодательством РФ.
    </p>

    <h2>2. Предмет</h2>
    <p>
      Оператор предоставляет Пользователю доступ к Сервису для создания
      совместных фото-альбомов, редактирования их содержимого и экспорта
      в PDF. Часть функций доступна только по платной подписке Pro.
    </p>

    <h2>3. Регистрация и аккаунт</h2>
    <ul>
      <li>Пользователь обязуется предоставлять достоверные данные при регистрации</li>
      <li>Пользователь самостоятельно обеспечивает сохранность пароля</li>
      <li>Все действия, совершённые под аккаунтом, считаются совершёнными Пользователем</li>
      <li>Пользователь может удалить аккаунт в любой момент</li>
    </ul>

    <h2>4. Контент</h2>
    <p>
      Пользователь сохраняет все права на загружаемые фотографии и другие файлы.
      Загружая контент, Пользователь подтверждает, что имеет право им распоряжаться
      и что он не нарушает права третьих лиц.
    </p>
    <p>
      Оператор не претендует на права собственности на пользовательский контент
      и не использует его в иных целях, кроме предоставления функционала Сервиса.
    </p>

    <h2>5. Подписка Pro</h2>
    <ul>
      <li>Стоимость Pro — {{ pro_price_rub }} ₽ в месяц</li>
      <li>Оплата через ЮKassa (банковские карты, СБП и др.)</li>
      <li>Подписка автоматически продлевается, если не отменена</li>
      <li>Отмена возможна в любой момент; доступ сохраняется до конца оплаченного периода</li>
      <li>Возврат средств — в течение 14 дней, если функционал Pro не использовался</li>
    </ul>

    <h2>6. Запрещено</h2>
    <ul>
      <li>Загружать контент незаконного характера</li>
      <li>Нарушать права третьих лиц (авторские, личные и т.д.)</li>
      <li>Пытаться взломать Сервис или обойти ограничения</li>
      <li>Использовать Сервис для рассылки спама или мошенничества</li>
    </ul>

    <h2>7. Ответственность</h2>
    <p>
      Сервис предоставляется «как есть». Оператор прилагает все усилия для
      стабильной работы, но не гарантирует отсутствие ошибок и перерывов.
      Оператор не несёт ответственности за содержимое, загруженное Пользователем.
    </p>

    <h2>8. Изменения</h2>
    <p>
      Оператор вправе изменять Соглашение. Актуальная версия всегда доступна
      по адресу /terms. Продолжая пользоваться Сервисом после изменений,
      Пользователь принимает новую редакцию.
    </p>

    <h2>9. Контакты</h2>
    <p>
      {{ legal_entity }}<br>
      ИНН: {{ legal_inn }}<br>
      Email: <a href="mailto:{{ legal_email }}">{{ legal_email }}</a>
    </p>

    <p class="legal-disclaimer">
      ⚠️ Это шаблон. Перед публикацией обязательно проконсультируйтесь с юристом
      и адаптируйте под ваши реальные условия.
    </p>
  </div>
</section>
{% endblock %}
''',

"templates/cookies.html": '''{% extends "base.html" %}
{% block title %}Политика cookies — {{ app_name }}{% endblock %}

{% block content %}
<section class="page-section">
  <div class="container legal">
    <h1>Политика использования cookies</h1>
    <p class="legal-meta">Редакция от 01.01.2025 · {{ legal_entity }}</p>

    <h2>1. Что такое cookies</h2>
    <p>
      Cookies — это небольшие текстовые файлы, которые сохраняются в вашем
      браузере при посещении сайта. Они помогают сайту «запоминать» ваши
      действия и настройки.
    </p>

    <h2>2. Какие cookies мы используем</h2>

    <h3>Строго необходимые</h3>
    <p>
      Обеспечивают работу Сервиса: аутентификация, сохранение сессии,
      защита от CSRF. Без них Сервис не работает. Согласие не требуется,
      но мы уведомляем вас об их использовании.
    </p>

    <h3>Функциональные</h3>
    <p>
      Запоминают ваши настройки: например, тему оформления, язык.
      Можно отключить в браузере, но часть функций может стать недоступной.
    </p>

    <h3>Аналитические</h3>
    <p>
      Используем для понимания того, как используется Сервис: какие страницы
      популярны, какие ошибки возникают. Это помогает нам улучшать продукт.
      Подключаются только после вашего согласия через cookie-баннер.
    </p>

    <h2>3. Как управлять cookies</h2>
    <p>
      Вы можете отключить cookies в настройках браузера. Инструкции:
    </p>
    <ul>
      <li><a href="https://support.google.com/chrome/answer/95647" target="_blank" rel="noopener">Chrome</a></li>
      <li><a href="https://support.mozilla.org/ru/kb/udalenie-kukov" target="_blank" rel="noopener">Firefox</a></li>
      <li><a href="https://support.apple.com/ru-ru/guide/safari/sfri11471/mac" target="_blank" rel="noopener">Safari</a></li>
      <li><a href="https://support.microsoft.com/ru-ru/microsoft-edge" target="_blank" rel="noopener">Edge</a></li>
    </ul>

    <h2>4. Согласие</h2>
    <p>
      При первом посещении вы видите cookie-баннер. Аналитические cookies
      подключаются только после нажатия «Принять». Отозвать согласие можно,
      очистив cookies в браузере.
    </p>

    <h2>5. Контакты</h2>
    <p>
      {{ legal_entity }}<br>
      Email: <a href="mailto:{{ legal_email }}">{{ legal_email }}</a>
    </p>
  </div>
</section>
{% endblock %}
''',

"templates/app.html": '''<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>{{ app_name }} — Редактор</title>
  <link rel="stylesheet" href="/static/css/site.css" />
  <link rel="stylesheet" href="/static/css/app.css" />
  <script src="https://cdnjs.cloudflare.com/ajax/libs/fabric.js/5.3.0/fabric.min.js"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js"></script>
</head>
<body class="page-app">

<div id="auth-screen" class="screen">
  <div class="auth-card">
    <a href="/" class="back-home">← На главную</a>
    <h1>📸 {{ app_name }}</h1>
    <p class="auth-subtitle">Совместные фото-альбомы</p>

    <div class="tabs">
      <button class="tab active" data-tab="login">Вход</button>
      <button class="tab" data-tab="register">Регистрация</button>
    </div>

    <div id="login-form" class="form-block">
      <input type="text" id="login-username" placeholder="Никнейм" autocomplete="username" />
      <input type="password" id="login-password" placeholder="Пароль" autocomplete="current-password" />
      <button id="login-btn" class="btn primary">Войти</button>
    </div>

    <div id="register-form" class="form-block hidden">
      <input type="text" id="register-username" placeholder="Никнейм (3-20, a-z 0-9 _)" autocomplete="username" />
      <input type="password" id="register-password" placeholder="Пароль (мин. 6)" autocomplete="new-password" />
      <input type="password" id="register-password2" placeholder="Повторите пароль" autocomplete="new-password" />
      <label class="checkbox-label">
        <input type="checkbox" id="register-agree" />
        <span>Я принимаю <a href="/terms" target="_blank">Пользовательское соглашение</a> и <a href="/privacy" target="_blank">Политику конфиденциальности</a></span>
      </label>
      <button id="register-btn" class="btn primary" disabled>Создать аккаунт</button>
    </div>
  </div>
</div>

<div id="dashboard-screen" class="screen hidden">
  <header class="app-header">
    <strong>📸 Мои альбомы</strong>
    <div class="app-header-actions">
      <span class="user-tag" id="user-display" title="Нажмите, чтобы скопировать свой ID"></span>
      <a href="/pricing" class="icon-btn" title="Тарифы">💎</a>
      <button id="logout-btn" class="icon-btn" title="Выйти">🚪</button>
    </div>
  </header>
  <div class="dashboard-body">
    <div class="create-block">
      <input type="text" id="new-album-title" placeholder="Название нового альбома" maxlength="100" />
      <button id="create-album-btn" class="btn primary">+ Создать</button>
    </div>
    <div id="albums-grid" class="albums-grid"></div>
    <div id="albums-empty" class="empty-state hidden">Пока нет альбомов. Создайте первый!</div>
  </div>
</div>

<div id="editor-screen" class="screen hidden">
  <header class="app-header">
    <div class="album-info">
      <button id="back-btn" class="icon-btn" title="К альбомам">←</button>
      <strong id="display-title">Альбом</strong>
    </div>
    <div class="app-header-actions">
      <button id="members-btn" class="icon-btn" title="Участники">👥</button>
      <button id="sync-btn" class="icon-btn" title="Обновить">🔄</button>
      <button id="save-btn" class="btn small primary" title="Сохранить">💾</button>
    </div>
  </header>
  <div class="page-bar">
    <button id="prev-page" class="btn tiny">◀</button>
    <span id="page-indicator">Страница 1 / 1</span>
    <button id="next-page" class="btn tiny">▶</button>
    <button id="add-page" class="btn tiny secondary">+ Лист</button>
  </div>
  <main class="canvas-wrapper">
    <canvas id="album-canvas"></canvas>
  </main>
  <div id="sticker-drawer" class="sticker-drawer hidden">
    <span>❤️</span><span>✨</span><span>🌸</span><span>🦋</span><span>🧸</span>
    <span>🎀</span><span>🍓</span><span>🌙</span><span>🔥</span><span>😂</span>
    <span>🥂</span><span>📸</span><span>💌</span><span>🌈</span><span>⭐</span>
  </div>
  <footer class="toolbar">
    <label class="tool-btn">🖼️<span>Фото</span>
      <input type="file" id="photo-upload" accept="image/*" hidden />
    </label>
    <button id="add-text-btn" class="tool-btn">🔤<span>Текст</span></button>
    <button id="toggle-stickers-btn" class="tool-btn">😍<span>Стикер</span></button>
    <button id="delete-obj-btn" class="tool-btn danger">🗑️<span>Удалить</span></button>
    <button id="export-pdf-btn" class="tool-btn accent">📄<span>В PDF</span></button>
  </footer>
</div>

<div id="invite-modal" class="modal hidden">
  <div class="modal-card">
    <h2>👥 Участники</h2>
    <div id="members-list"></div>
    <div class="invite-row">
      <input type="text" id="invite-input" placeholder="Никнейм или ID друга" />
      <button id="invite-btn" class="btn primary">Пригласить</button>
    </div>
    <p class="hint">Друг должен быть зарегистрирован. Он увидит альбом в своём списке.</p>
    <button id="close-invite" class="btn secondary">Закрыть</button>
  </div>
</div>

<div id="toast" class="toast hidden"></div>

<script src="/static/js/site.js" defer></script>
<script src="/static/js/editor.js" defer></script>
</body>
</html>
''',

"static/css/site.css": '''/* Общие стили сайта: header, footer, лендинг, юр. страницы */

* { box-sizing: border-box; margin: 0; padding: 0; }

:root {
  --pink: #ec4899;
  --pink-soft: #fce7f3;
  --pink-dark: #db2777;
  --indigo: #4f46e5;
  --indigo-soft: #eef2ff;
  --gray-50: #f9fafb;
  --gray-100: #f3f4f6;
  --gray-200: #e5e7eb;
  --gray-500: #6b7280;
  --gray-700: #374151;
  --gray-900: #1f2937;
  --text: #1f2937;
  --bg: #ffffff;
  --radius: 12px;
  --radius-lg: 20px;
}

html { scroll-behavior: smooth; }

body {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", sans-serif;
  color: var(--text);
  background: var(--bg);
  line-height: 1.5;
  -webkit-font-smoothing: antialiased;
}

a { color: var(--pink-dark); text-decoration: none; }
a:hover { text-decoration: underline; }

.container { max-width: 1120px; margin: 0 auto; padding: 0 20px; }

/* Header */
.site-header {
  position: sticky; top: 0; z-index: 40;
  background: rgba(255,255,255,0.95);
  backdrop-filter: blur(8px);
  border-bottom: 1px solid var(--gray-200);
}
.header-inner { display: flex; justify-content: space-between; align-items: center; height: 64px; }
.logo { display: flex; align-items: center; gap: 8px; font-size: 18px; font-weight: 700; color: var(--text); }
.logo:hover { text-decoration: none; }
.logo-emoji { font-size: 22px; }
.main-nav { display: flex; gap: 8px; align-items: center; }
.nav-link {
  color: var(--gray-700); padding: 8px 14px; border-radius: 10px;
  font-size: 14px; font-weight: 500; transition: 0.15s;
}
.nav-link:hover { background: var(--gray-100); text-decoration: none; }
.nav-link-cta { background: var(--pink); color: white; }
.nav-link-cta:hover { background: var(--pink-dark); }

/* Footer */
.site-footer { background: var(--gray-50); border-top: 1px solid var(--gray-200); padding: 48px 0 24px; margin-top: 80px; }
.footer-inner { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 32px; margin-bottom: 32px; }
.footer-col { display: flex; flex-direction: column; gap: 8px; font-size: 14px; color: var(--gray-500); }
.footer-col strong { color: var(--text); font-size: 15px; margin-bottom: 4px; }
.footer-col a { color: var(--gray-700); }
.footer-note { color: var(--gray-500); }
.footer-bottom {
  border-top: 1px solid var(--gray-200); padding-top: 20px;
  display: flex; justify-content: space-between; font-size: 13px; color: var(--gray-500);
}

/* Buttons */
.btn {
  display: inline-block; border: none; border-radius: var(--radius);
  padding: 12px 20px; font-size: 15px; font-weight: 600;
  cursor: pointer; transition: 0.15s; text-decoration: none;
  font-family: inherit;
}
.btn:hover { text-decoration: none; }
.btn:active { transform: scale(0.98); }
.btn.primary { background: var(--pink); color: #fff; }
.btn.primary:hover { background: var(--pink-dark); }
.btn.primary:disabled { background: var(--gray-200); color: var(--gray-500); cursor: not-allowed; }
.btn.secondary { background: var(--indigo-soft); color: var(--indigo); }
.btn.secondary:hover { background: #e0e7ff; }
.btn.small { padding: 8px 14px; font-size: 13px; }
.btn.large { padding: 14px 28px; font-size: 16px; }

/* Hero */
.hero { padding: 80px 0 60px; background: linear-gradient(135deg, #fdf2f8 0%, #eef2ff 100%); }
.hero-inner { display: grid; grid-template-columns: 1fr 1fr; gap: 60px; align-items: center; }
.hero-text h1 { font-size: 42px; line-height: 1.15; letter-spacing: -0.02em; margin-bottom: 20px; }
.hero-sub { font-size: 18px; color: var(--gray-500); line-height: 1.6; margin-bottom: 32px; }
.hero-cta { display: flex; gap: 12px; margin-bottom: 16px; flex-wrap: wrap; }
.hero-note { font-size: 14px; color: var(--gray-500); }

.hero-preview { display: flex; justify-content: center; }
.preview-frame {
  background: #fff; border-radius: 16px; padding: 16px;
  box-shadow: 0 20px 50px rgba(0,0,0,0.12);
  transform: rotate(-2deg);
  max-width: 320px; width: 100%;
}
.preview-page {
  background: linear-gradient(135deg, #fdf2f8, #eef2ff);
  border-radius: 8px; aspect-ratio: 3 / 4;
  display: flex; flex-direction: column; justify-content: center; align-items: center;
  gap: 12px; position: relative; overflow: hidden;
}
.preview-photo { font-size: 80px; }
.preview-sticker { position: absolute; top: 16px; right: 16px; font-size: 32px; }
.preview-caption { font-weight: 700; color: var(--pink-dark); font-size: 16px; }

/* Features */
.features, .trust { padding: 80px 0; }
.features { background: #fff; }
.trust { background: var(--gray-50); }
.section-title { font-size: 32px; text-align: center; margin-bottom: 48px; letter-spacing: -0.02em; }

.features-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 20px; }
.feature-card { background: var(--gray-50); border-radius: var(--radius-lg); padding: 28px; transition: 0.2s; }
.feature-card:hover { transform: translateY(-3px); box-shadow: 0 10px 24px rgba(0,0,0,0.06); }
.feature-icon { font-size: 36px; margin-bottom: 14px; }
.feature-card h3 { font-size: 18px; margin-bottom: 8px; }
.feature-card p { font-size: 15px; color: var(--gray-500); line-height: 1.6; }

/* Trust */
.trust-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 20px; }
.trust-card { background: #fff; border: 1px solid var(--gray-200); border-radius: var(--radius-lg); padding: 28px; }
.trust-card h3 { font-size: 17px; margin-bottom: 10px; }
.trust-card p { font-size: 14px; color: var(--gray-500); line-height: 1.6; }

/* CTA */
.cta-section { padding: 80px 0; background: linear-gradient(135deg, var(--pink) 0%, var(--indigo) 100%); color: #fff; text-align: center; }
.cta-section h2 { font-size: 32px; margin-bottom: 12px; letter-spacing: -0.02em; }
.cta-section p { font-size: 18px; margin-bottom: 32px; opacity: 0.9; }
.cta-section .btn.primary { background: #fff; color: var(--pink-dark); }
.cta-section .btn.primary:hover { background: var(--gray-100); }

/* Legal pages */
.page-section { padding: 60px 0 80px; }
.page-section h1 { font-size: 36px; letter-spacing: -0.02em; margin-bottom: 12px; }
.lead { font-size: 18px; color: var(--gray-500); margin-bottom: 40px; max-width: 640px; }
.legal { max-width: 780px; }
.legal-meta { color: var(--gray-500); font-size: 14px; margin-bottom: 32px; }
.legal h2 { font-size: 22px; margin: 32px 0 12px; letter-spacing: -0.01em; }
.legal h3 { font-size: 17px; margin: 20px 0 8px; }
.legal p, .legal li { font-size: 15px; line-height: 1.7; color: var(--gray-700); margin-bottom: 12px; }
.legal ul { padding-left: 24px; margin-bottom: 16px; }
.legal-disclaimer {
  margin-top: 40px; padding: 16px; background: #fef3c7;
  border-radius: var(--radius); font-size: 13px; color: #92400e;
}

/* Pricing */
.pricing-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 24px; max-width: 780px; margin: 0 auto 60px; }
.pricing-card { background: #fff; border: 2px solid var(--gray-200); border-radius: var(--radius-lg); padding: 32px; position: relative; }
.pricing-card.featured { border-color: var(--pink); box-shadow: 0 10px 30px rgba(236,72,153,0.15); }
.badge-pro {
  position: absolute; top: -12px; right: 20px;
  background: var(--pink); color: #fff;
  padding: 4px 12px; border-radius: 20px; font-size: 12px; font-weight: 700;
}
.pricing-card h3 { font-size: 22px; margin-bottom: 12px; }
.price { font-size: 42px; font-weight: 800; letter-spacing: -0.02em; margin-bottom: 24px; }
.price span { font-size: 16px; color: var(--gray-500); font-weight: 500; }
.features-list { list-style: none; padding: 0; margin-bottom: 28px; }
.features-list li { padding: 8px 0; font-size: 15px; color: var(--gray-700); }
.pricing-card .btn { width: 100%; text-align: center; }
.hint-small { font-size: 12px; color: var(--gray-500); margin-top: 12px; text-align: center; }

.faq { max-width: 720px; margin: 0 auto; }
.faq h2 { font-size: 26px; margin-bottom: 20px; letter-spacing: -0.01em; }
.faq details { border-bottom: 1px solid var(--gray-200); padding: 16px 0; }
.faq summary { font-weight: 600; cursor: pointer; padding: 4px 0; }
.faq summary:hover { color: var(--pink-dark); }
.faq details p { margin-top: 12px; color: var(--gray-500); }

/* Cookie banner */
.cookie-banner {
  position: fixed; bottom: 16px; left: 16px; right: 16px;
  background: var(--gray-900); color: #fff;
  border-radius: var(--radius-lg); padding: 16px 20px;
  z-index: 100; box-shadow: 0 10px 30px rgba(0,0,0,0.2);
}
.cookie-content { display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap; }
.cookie-content a { color: #fbcfe8; }

.hidden { display: none !important; }

/* Mobile */
@media (max-width: 860px) {
  .hero-inner { grid-template-columns: 1fr; gap: 40px; }
  .hero-text h1 { font-size: 30px; }
  .hero-sub { font-size: 16px; }
  .section-title { font-size: 26px; }
  .hero-preview { order: -1; }
  .main-nav .nav-link:not(.nav-link-cta) { display: none; }
  .footer-bottom { flex-direction: column; gap: 8px; text-align: center; }
}
''',

"static/css/app.css": '''/* Стили для страницы /app (приложение: auth, dashboard, editor) */

body.page-app { background: #f3f4f8; height: 100dvh; overflow: hidden; }

.screen { height: 100dvh; display: flex; flex-direction: column; }

/* Auth */
#auth-screen {
  justify-content: center; align-items: center; padding: 20px;
  background: linear-gradient(135deg, #fdf2f8 0%, #eef2ff 100%);
  overflow-y: auto;
}
.auth-card {
  background: #fff; padding: 28px 22px; border-radius: 20px;
  width: 100%; max-width: 380px; box-shadow: 0 10px 25px rgba(0,0,0,0.07);
  text-align: center;
}
.back-home { display: block; text-align: left; font-size: 13px; color: #6b7280; margin-bottom: 16px; }
.auth-card h1 { font-size: 24px; margin-bottom: 4px; }
.auth-subtitle { font-size: 14px; color: #6b7280; margin-bottom: 20px; }

.tabs { display: flex; background: #f3f4f6; border-radius: 12px; padding: 4px; margin-bottom: 16px; }
.tab { flex: 1; border: none; background: none; padding: 10px; font-size: 14px; font-weight: 600; border-radius: 8px; cursor: pointer; color: #6b7280; }
.tab.active { background: #fff; color: #ec4899; box-shadow: 0 2px 8px rgba(0,0,0,0.05); }

.form-block { display: flex; flex-direction: column; gap: 10px; }
.form-block input {
  padding: 12px 14px; border: 1.5px solid #e5e7eb; border-radius: 12px;
  font-size: 16px; outline: none; width: 100%; font-family: inherit;
}
.form-block input:focus { border-color: #ec4899; }
.checkbox-label {
  display: flex; align-items: flex-start; gap: 8px; font-size: 12px;
  color: #6b7280; text-align: left; line-height: 1.4; cursor: pointer;
}
.checkbox-label input[type="checkbox"] { width: auto; margin-top: 2px; }

/* Dashboard / Editor header */
#dashboard-screen, #editor-screen { background: #fff; }
.app-header {
  background: #fff; padding: 10px 14px; display: flex;
  justify-content: space-between; align-items: center;
  border-bottom: 1px solid #e5e7eb; gap: 8px;
}
.app-header-actions { display: flex; gap: 8px; align-items: center; }
.user-tag {
  background: #fce7f3; color: #db2777; padding: 6px 10px;
  border-radius: 8px; font-size: 12px; font-weight: 600;
  cursor: pointer; max-width: 160px; overflow: hidden;
  text-overflow: ellipsis; white-space: nowrap;
}
.icon-btn { background: #f3f4f6; border: none; border-radius: 10px; padding: 7px 10px; font-size: 15px; cursor: pointer; text-decoration: none; color: inherit; }

/* Dashboard */
.dashboard-body { flex: 1; overflow-y: auto; padding: 16px; max-width: 900px; margin: 0 auto; width: 100%; }
.create-block { display: flex; gap: 10px; margin-bottom: 20px; }
.create-block input {
  flex: 1; padding: 12px 14px; border: 1.5px solid #e5e7eb; border-radius: 12px;
  font-size: 16px; outline: none; font-family: inherit;
}
.create-block input:focus { border-color: #ec4899; }
.albums-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 12px; }
.album-card {
  background: #fff; border: 1px solid #e5e7eb; border-radius: 16px;
  padding: 16px; cursor: pointer; position: relative; transition: 0.15s;
}
.album-card:hover { transform: translateY(-2px); box-shadow: 0 6px 16px rgba(0,0,0,0.08); }
.album-card .album-title { font-size: 16px; font-weight: 700; margin-bottom: 6px; word-break: break-word; padding-right: 60px; }
.album-card .album-meta { font-size: 12px; color: #6b7280; margin-top: 4px; }
.card-delete {
  position: absolute; top: 10px; right: 10px;
  background: #fee2e2; border: none; color: #dc2626;
  border-radius: 8px; padding: 4px 8px; font-size: 11px; cursor: pointer;
  opacity: 0; transition: 0.15s;
}
.album-card:hover .card-delete { opacity: 1; }
.empty-state { text-align: center; padding: 40px 20px; color: #9ca3af; font-size: 14px; }

/* Editor */
.page-bar {
  display: flex; justify-content: center; align-items: center; gap: 10px;
  padding: 6px; background: #f9fafb; font-size: 13px; border-bottom: 1px solid #e5e7eb;
}
.canvas-wrapper { flex: 1; display: flex; justify-content: center; align-items: center; padding: 10px; overflow: hidden; touch-action: none; }
.canvas-container { box-shadow: 0 8px 24px rgba(0,0,0,0.12); background: #fff; border-radius: 4px; }
.sticker-drawer {
  background: #fff; padding: 10px; display: flex; flex-wrap: wrap;
  justify-content: center; gap: 10px; border-top: 1px solid #e5e7eb; font-size: 26px;
}
.sticker-drawer span { cursor: pointer; user-select: none; transition: transform 0.1s; }
.sticker-drawer span:active { transform: scale(1.25); }
.toolbar { background: #fff; display: grid; grid-template-columns: repeat(5, 1fr); padding: 8px 4px; border-top: 1px solid #e5e7eb; }
.tool-btn { background: none; border: none; display: flex; flex-direction: column; align-items: center; gap: 3px; font-size: 20px; color: #374151; cursor: pointer; font-family: inherit; }
.tool-btn span { font-size: 11px; font-weight: 500; }
.tool-btn.danger { color: #ef4444; }
.tool-btn.accent { color: #4f46e5; }

.btn { border: none; border-radius: 12px; padding: 12px 16px; font-size: 15px; font-weight: 600; cursor: pointer; transition: 0.15s; font-family: inherit; }
.btn:active { transform: scale(0.97); }
.btn.primary { background: #ec4899; color: #fff; }
.btn.primary:disabled { background: #e5e7eb; color: #9ca3af; cursor: not-allowed; }
.btn.secondary { background: #eef2ff; color: #4f46e5; }
.btn.small { padding: 8px 14px; font-size: 13px; }
.btn.tiny { padding: 5px 10px; font-size: 13px; background: #fff; border: 1px solid #e5e7eb; }
.btn.tiny.danger { background: #fee2e2; color: #dc2626; border: none; }

/* Modal */
.modal { position: fixed; inset: 0; background: rgba(0,0,0,0.5); display: flex; justify-content: center; align-items: center; padding: 20px; z-index: 50; }
.modal-card { background: #fff; border-radius: 20px; padding: 24px; width: 100%; max-width: 420px; max-height: 80vh; overflow-y: auto; }
.modal-card h2 { font-size: 20px; margin-bottom: 16px; }
.member-row { display: flex; justify-content: space-between; align-items: center; padding: 10px 12px; background: #f9fafb; border-radius: 10px; margin-bottom: 8px; gap: 8px; }
.member-info { font-size: 14px; word-break: break-all; }
.member-info small { color: #9ca3af; font-size: 11px; }
.invite-row { display: flex; gap: 8px; margin: 16px 0 8px; }
.invite-row input { flex: 1; padding: 10px 12px; border: 1.5px solid #e5e7eb; border-radius: 10px; font-size: 14px; outline: none; font-family: inherit; }
.hint { font-size: 12px; color: #9ca3af; margin-bottom: 16px; }

/* Toast */
.toast {
  position: fixed; top: 64px; left: 50%; transform: translateX(-50%);
  background: rgba(17,24,39,0.9); color: #fff;
  padding: 8px 16px; border-radius: 20px; font-size: 13px; z-index: 100;
  white-space: nowrap; max-width: 90vw; overflow: hidden; text-overflow: ellipsis;
}
''',

"static/js/site.js": '''// Cookie-баннер и общие утилиты для всех страниц сайта

(function () {
  const KEY = "cookie_consent_v1";
  const banner = document.getElementById("cookie-banner");
  const acceptBtn = document.getElementById("cookie-accept");

  if (banner && !localStorage.getItem(KEY)) {
    banner.classList.remove("hidden");
  }

  if (acceptBtn) {
    acceptBtn.onclick = function () {
      localStorage.setItem(KEY, "accepted");
      if (banner) banner.classList.add("hidden");
      // TODO: здесь можно подключить Яндекс.Метрику / GA
    };
  }
})();
''',

"static/js/editor.js": '''// Приложение: auth, dashboard, editor
// Все запросы — на /api/v1/...

const API = "/api/v1";

let authToken = localStorage.getItem("token") || null;
let currentUser = null;
let canvas;
let currentAlbum = null;
let pages = [{ objects: [] }];
let currentPage = 0;
let autosaveTimer = null;
const BASE_W = 420;
const BASE_H = 594;

function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => el.classList.add("hidden"), 2500);
}

function escapeHtml(s) {
  return String(s).replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
}

async function apiFetch(url, opts) {
  opts = opts || {};
  const headers = Object.assign({}, opts.headers || {});
  if (authToken) headers["Authorization"] = "Bearer " + authToken;
  const res = await fetch(url, Object.assign({}, opts, { headers }));
  if (res.status === 401) {
    doLogout();
    throw new Error("unauthorized");
  }
  return res;
}

function showScreen(name) {
  ["auth", "dashboard", "editor"].forEach(function (s) {
    const el = document.getElementById(s + "-screen");
    if (el) el.classList.toggle("hidden", s !== name);
  });
}

function doLogout() {
  authToken = null;
  currentUser = null;
  localStorage.removeItem("token");
  showScreen("auth");
}

/* Tabs */
document.querySelectorAll(".tab").forEach(function (t) {
  t.onclick = function () {
    document.querySelectorAll(".tab").forEach(x => x.classList.remove("active"));
    t.classList.add("active");
    const which = t.dataset.tab;
    document.getElementById("login-form").classList.toggle("hidden", which !== "login");
    document.getElementById("register-form").classList.toggle("hidden", which !== "register");
  };
});

/* Register: enable button only when checkbox is checked */
const agreeCb = document.getElementById("register-agree");
const regBtn = document.getElementById("register-btn");
if (agreeCb && regBtn) {
  agreeCb.onchange = function () {
    regBtn.disabled = !agreeCb.checked;
  };
}

/* Auth */
document.getElementById("login-btn").onclick = async function () {
  const username = document.getElementById("login-username").value.trim();
  const password = document.getElementById("login-password").value;
  if (!username || !password) return showToast("Заполните оба поля");
  const res = await fetch(`${API}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (res.status === 429) return showToast("Слишком много попыток, подождите");
  if (!res.ok) return showToast("Неверный логин или пароль");
  const data = await res.json();
  authToken = data.token;
  localStorage.setItem("token", authToken);
  currentUser = { id: data.id, username: data.username };
  await openDashboard();
};

document.getElementById("register-btn").onclick = async function () {
  const username = document.getElementById("register-username").value.trim();
  const p1 = document.getElementById("register-password").value;
  const p2 = document.getElementById("register-password2").value;
  if (p1.length < 6) return showToast("Пароль минимум 6 символов");
  if (p1 !== p2) return showToast("Пароли не совпадают");
  if (!agreeCb.checked) return showToast("Примите условия");
  const res = await fetch(`${API}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password: p1 }),
  });
  if (res.status === 429) return showToast("Слишком много попыток");
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    return showToast(err.detail || "Не удалось зарегистрироваться");
  }
  const data = await res.json();
  authToken = data.token;
  localStorage.setItem("token", authToken);
  currentUser = { id: data.id, username: data.username };
  await openDashboard();
  showToast("Добро пожаловать, " + data.username + "!");
};

document.getElementById("logout-btn").onclick = function () {
  if (confirm("Выйти из аккаунта?")) doLogout();
};

/* Dashboard */
async function openDashboard() {
  showScreen("dashboard");
  const userEl = document.getElementById("user-display");
  userEl.textContent = currentUser.username + " · " + currentUser.id;
  userEl.onclick = function () {
    navigator.clipboard.writeText(currentUser.id).then(
      () => showToast("ID скопирован: " + currentUser.id),
      () => showToast("Ваш ID: " + currentUser.id)
    );
  };
  await loadDashboard();
}

async function loadDashboard() {
  const res = await apiFetch(`${API}/albums`);
  const albums = await res.json();
  const grid = document.getElementById("albums-grid");
  grid.innerHTML = "";
  const empty = document.getElementById("albums-empty");
  if (!albums.length) {
    empty.classList.remove("hidden");
    return;
  }
  empty.classList.add("hidden");
  for (const a of albums) {
    const card = document.createElement("div");
    card.className = "album-card";
    const isOwner = a.owner_id === currentUser.id;
    card.innerHTML =
      '<div class="album-title">' + escapeHtml(a.title) + '</div>' +
      '<div class="album-meta">' + (isOwner ? "👑 Ваш альбом" : "👥 От " + escapeHtml(a.owner_username)) + '</div>' +
      '<div class="album-meta">👥 ' + a.member_count + ' · ' + new Date(a.updated_at).toLocaleDateString("ru") + '</div>' +
      (isOwner ? '<button class="card-delete">Удалить</button>' : "");
    card.onclick = function (e) {
      if (e.target.classList.contains("card-delete")) return;
      openEditor(a.id);
    };
    const delBtn = card.querySelector(".card-delete");
    if (delBtn) {
      delBtn.onclick = async function (e) {
        e.stopPropagation();
        if (!confirm('Удалить альбом «' + a.title + '»? Это навсегда.')) return;
        const r = await apiFetch(`${API}/albums/${a.id}`, { method: "DELETE" });
        if (r.ok) { showToast("Альбом удалён"); loadDashboard(); }
        else showToast("Не удалось удалить");
      };
    }
    grid.appendChild(card);
  }
}

document.getElementById("create-album-btn").onclick = async function () {
  const titleInput = document.getElementById("new-album-title");
  const title = titleInput.value.trim() || "Новый альбом";
  const res = await apiFetch(`${API}/albums`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title }),
  });
  if (!res.ok) return showToast("Не удалось создать");
  const album = await res.json();
  titleInput.value = "";
  await openEditor(album.id);
};

/* Editor */
async function openEditor(albumId) {
  const res = await apiFetch(`${API}/albums/${albumId}`);
  if (!res.ok) return showToast("Альбом не найден");
  currentAlbum = await res.json();
  pages = JSON.parse(currentAlbum.pages_json || '[{"objects":[]}]');
  if (!pages.length) pages = [{ objects: [] }];
  currentPage = 0;
  document.getElementById("display-title").textContent = currentAlbum.title;
  showScreen("editor");
  if (!canvas) initCanvas();
  else handleResize();
  loadPage(0);
}

document.getElementById("back-btn").onclick = async function () {
  clearTimeout(autosaveTimer);
  await persist();
  showScreen("dashboard");
  await loadDashboard();
};

document.getElementById("save-btn").onclick = async function () {
  const ok = await persist();
  if (ok) showToast("Сохранено ✓");
};

document.getElementById("sync-btn").onclick = async function () {
  const res = await apiFetch(`${API}/albums/${currentAlbum.id}`);
  if (!res.ok) { showToast("Нет доступа к альбому"); return; }
  const data = await res.json();
  pages = JSON.parse(data.pages_json);
  if (currentPage >= pages.length) currentPage = pages.length - 1;
  loadPage(currentPage);
  showToast("Обновлено ✓");
};

function fitScale() {
  const wrapper = document.querySelector(".canvas-wrapper");
  const maxW = wrapper.clientWidth - 20;
  const maxH = wrapper.clientHeight - 20;
  return Math.min(maxW / BASE_W, maxH / BASE_H, 1.3);
}

function initCanvas() {
  const scale = fitScale();
  canvas = new fabric.Canvas("album-canvas", {
    width: Math.round(BASE_W * scale),
    height: Math.round(BASE_H * scale),
    backgroundColor: "#ffffff",
    preserveObjectStacking: true,
  });
  canvas.setZoom(scale);
  ["object:modified", "object:added", "object:removed"].forEach(function (ev) {
    canvas.on(ev, scheduleAutosave);
  });
  window.addEventListener("resize", handleResize);
}

function handleResize() {
  if (!canvas) return;
  const scale = fitScale();
  canvas.setDimensions({
    width: Math.round(BASE_W * scale),
    height: Math.round(BASE_H * scale),
  });
  canvas.setZoom(scale);
  canvas.calcOffset();
  canvas.renderAll();
}

function snapshotCurrentPage() {
  if (!canvas) return;
  pages[currentPage] = canvas.toJSON();
}

function loadPage(index) {
  currentPage = index;
  document.getElementById("page-indicator").textContent =
    "Страница " + (currentPage + 1) + " / " + pages.length;
  canvas.clear();
  canvas.backgroundColor = "#ffffff";
  canvas.loadFromJSON(pages[currentPage], function () { canvas.renderAll(); });
}

async function persist() {
  if (!currentAlbum || !authToken) return false;
  snapshotCurrentPage();
  try {
    const res = await apiFetch(`${API}/albums/${currentAlbum.id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pages_json: JSON.stringify(pages) }),
    });
    return res.ok;
  } catch (e) { return false; }
}

function scheduleAutosave() {
  clearTimeout(autosaveTimer);
  autosaveTimer = setTimeout(async function () {
    const ok = await persist();
    if (ok) showToast("Автосохранение ✓");
  }, 1200);
}

document.getElementById("prev-page").onclick = function () {
  if (currentPage > 0) { snapshotCurrentPage(); loadPage(currentPage - 1); }
};
document.getElementById("next-page").onclick = function () {
  if (currentPage < pages.length - 1) { snapshotCurrentPage(); loadPage(currentPage + 1); }
};
document.getElementById("add-page").onclick = function () {
  snapshotCurrentPage();
  pages.push({ objects: [] });
  loadPage(pages.length - 1);
  showToast("Добавлен лист");
  scheduleAutosave();
};

document.getElementById("photo-upload").onchange = async function (e) {
  const file = e.target.files[0];
  if (!file) return;
  if (file.size > 10 * 1024 * 1024) {
    showToast("Файл больше 10 МБ");
    e.target.value = "";
    return;
  }
  showToast("Загрузка...");
  const fd = new FormData();
  fd.append("file", file);
  try {
    const res = await apiFetch(`${API}/upload`, { method: "POST", body: fd });
    if (!res.ok) { showToast("Ошибка загрузки"); return; }
    const data = await res.json();
    fabric.Image.fromURL(data.url, function (img) {
      img.scaleToWidth(220);
      img.set({ left: 90, top: 120, cornerColor: "#ec4899", cornerSize: 12, transparentCorners: false });
      canvas.add(img);
      canvas.setActiveObject(img);
    });
  } catch (err) {}
  e.target.value = "";
};

document.getElementById("add-text-btn").onclick = function () {
  const text = new fabric.IText("Наша подпись ✨", {
    left: 100, top: 250, fontSize: 24, fill: "#1f2937", fontFamily: "sans-serif",
    cornerColor: "#ec4899", cornerSize: 12,
  });
  canvas.add(text);
  canvas.setActiveObject(text);
};

const drawer = document.getElementById("sticker-drawer");
document.getElementById("toggle-stickers-btn").onclick = function () { drawer.classList.toggle("hidden"); };
drawer.querySelectorAll("span").forEach(function (el) {
  el.onclick = function () {
    const sticker = new fabric.Text(el.textContent, {
      left: 160, top: 200, fontSize: 64,
      cornerColor: "#ec4899", cornerSize: 12,
    });
    canvas.add(sticker);
    canvas.setActiveObject(sticker);
    drawer.classList.add("hidden");
  };
});

document.getElementById("delete-obj-btn").onclick = function () {
  const active = canvas.getActiveObject();
  if (active) canvas.remove(active);
  else showToast("Выберите объект");
};

document.getElementById("export-pdf-btn").onclick = async function () {
  showToast("Собираем PDF...");
  snapshotCurrentPage();
  const savedPage = currentPage;
  const jsPDF = window.jspdf.jsPDF;
  const pdf = new jsPDF({ orientation: "portrait", unit: "mm", format: "a4" });
  for (let i = 0; i < pages.length; i++) {
    await new Promise(function (resolve) {
      canvas.clear();
      canvas.backgroundColor = "#ffffff";
      canvas.loadFromJSON(pages[i], function () {
        canvas.renderAll();
        const multiplier = Math.max(1, 2000 / canvas.getWidth());
        const imgData = canvas.toDataURL({ format: "jpeg", quality: 0.95, multiplier: multiplier });
        if (i > 0) pdf.addPage();
        pdf.addImage(imgData, "JPEG", 0, 0, 210, 297);
        resolve();
      });
    });
  }
  loadPage(savedPage);
  pdf.save("album_" + currentAlbum.id + ".pdf");
  showToast("PDF готов!");
};

const inviteModal = document.getElementById("invite-modal");

document.getElementById("members-btn").onclick = async function () {
  inviteModal.classList.remove("hidden");
  await renderMembers();
};

document.getElementById("close-invite").onclick = function () { inviteModal.classList.add("hidden"); };

async function renderMembers() {
  const res = await apiFetch(`${API}/albums/${currentAlbum.id}/members`);
  if (!res.ok) return;
  const data = await res.json();
  const list = document.getElementById("members-list");
  list.innerHTML = "";
  for (const m of data.members) {
    const isOwner = m.user_id === data.owner_id;
    const isMe = m.user_id === currentUser.id;
    const row = document.createElement("div");
    row.className = "member-row";
    row.innerHTML = '<div class="member-info">' + (isOwner ? "👑" : "👤") + " " +
      escapeHtml(m.username) + ' <small>(' + m.user_id + ')' + (isMe ? " — вы" : "") + '</small></div>';
    if (!isOwner && (data.owner_id === currentUser.id || isMe)) {
      const btn = document.createElement("button");
      btn.className = "btn tiny danger";
      btn.textContent = isMe ? "Выйти" : "Удалить";
      btn.onclick = async function () {
        if (!confirm(isMe ? "Выйти из альбома?" : "Удалить участника?")) return;
        const r = await apiFetch(`${API}/albums/${currentAlbum.id}/members/${m.user_id}`, { method: "DELETE" });
        if (r.ok) {
          if (isMe) {
            inviteModal.classList.add("hidden");
            showScreen("dashboard");
            await loadDashboard();
            showToast("Вы вышли из альбома");
          } else {
            await renderMembers();
            showToast("Участник удалён");
          }
        } else showToast("Не удалось");
      };
      row.appendChild(btn);
    }
    list.appendChild(row);
  }
}

document.getElementById("invite-btn").onclick = async function () {
  const input = document.getElementById("invite-input");
  const q = input.value.trim();
  if (!q) return;
  const res = await apiFetch(`${API}/albums/${currentAlbum.id}/members`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query: q }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    return showToast(err.detail || "Не удалось пригласить");
  }
  const data = await res.json();
  input.value = "";
  showToast("Приглашён " + data.user.username + "!");
  await renderMembers();
};

/* Start */
window.addEventListener("DOMContentLoaded", async function () {
  if (authToken) {
    try {
      const res = await apiFetch(`${API}/auth/me`);
      if (res.ok) {
        const me = await res.json();
        currentUser = { id: me.id, username: me.username };
        await openDashboard();
        return;
      }
    } catch (e) {}
  }
  showScreen("auth");
});
''',

"static/img/favicon.svg": '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
  <rect width="100" height="100" rx="20" fill="#ec4899"/>
  <text x="50" y="68" font-size="60" text-anchor="middle" font-family="sans-serif">📸</text>
</svg>
''',

"static/robots.txt": '''User-agent: *
Allow: /
Disallow: /app
Disallow: /api/

Sitemap: /sitemap.xml
''',

}

for path, content in files.items():
    parent = os.path.dirname(path) or "."
    os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

# Обновляем .gitignore, чтобы legacy не висел лишним
print(f"Создано/обновлено файлов: {len(files)}")
print()
print("Дальше:")
print("  1) Убедись, что установлен jinja2: pip install jinja2")
print("  2) uvicorn app.main:app --reload")
print("  3) Открой http://localhost:8000 - увидишь лендинг")
print("  4) http://localhost:8000/app - приложение")
print("  5) http://localhost:8000/privacy, /terms, /cookies, /pricing")