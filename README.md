# 📸 Pair Album — совместные фото-альбомы

Продукт для создания совместных фото-альбомов с друзьями: регистрация, приглашения по нику, редактирование в браузере, экспорт в PDF для печати. Подписка Pro открывает безлимит альбомов и премиум-контент.

**Статус:** MVP работает (регистрация, альбомы, приглашения). В активной разработке — лендинг, OAuth, платежи, админка.

---

## 📌 Оглавление

1. [Видение продукта](#видение-продукта)
2. [Стек технологий](#стек-технологий)
3. [Структура проекта](#структура-проекта)
4. [Схема БД](#схема-бд)
5. [Дорожная карта](#дорожная-карта)
6. [Быстрый старт (dev)](#быстрый-старт-dev)
7. [Переменные окружения](#переменные-окружения)
8. [Тарифы](#тарифы)
9. [Юридические заметки (ИП, 152-ФЗ)](#юридические-заметки-ип-152-фз)
10. [Правила разработки](#правила-разработки)
11. [Чек-лист перед продакшеном](#чек-лист-перед-продакшеном)
12. [Полезные ссылки](#полезные-ссылки)

---

## Видение продукта

**Для кого:** пары, друзья, семьи, которые хотят вести общий фотоальбом и печатать его.

**Проблема:** совместные альбомы делают в мессенджерах или Google Photos, но потом сложно собрать в единый макет и распечатать.

**Решение:** браузерный редактор, где несколько людей создают альбом вместе, а на выходе — готовый PDF для типографии.

**Монетизация:** подписка Pro 225 ₽/мес — безлимит альбомов, премиум-стикеры, загрузка фото в высоком разрешении.

**Принципы:**
- Приватность: фото доступны только участникам альбома, никогда не публикуются публично
- Простота: редактор работает в браузере телефона, ничего не устанавливать
- Результат: PDF формата A4, готовый к печати

---

## Стек технологий

### Backend
- **Python 3.12** + **FastAPI**
- **SQLAlchemy 2.0 (async)** + **Alembic** (миграции)
- **PostgreSQL 16** (dev и prod — одинаково)
- **Redis 7** — rate-limit, кэш OAuth-сессий, брокер для ARQ
- **ARQ** — фоновые задачи (автоплатежи, email)
- **Pydantic Settings** — конфиг из `.env`

### Auth
- Свои JWT (HMAC-SHA256) + PBKDF2 для паролей
- OAuth: **`fastapi-sso`** (Яндекс ID, VK ID, Google)

### Платежи
- **`yookassa-sdk-python`** — платежи и автоплатежи
- Вебхуки + ARQ-крон для рекуррентных списаний

### Хранилище
- Dev: локальная папка `static/uploads/`
- Prod: **Yandex Object Storage** (S3-совместимое)

### Frontend
- Лендинг и юр. страницы: **Jinja2** (серверный рендер)
- Редактор: **Vanilla JS + Fabric.js 5.x**
- PDF: **jsPDF**

### Инфраструктура
- **Docker + docker-compose** (dev и prod)
- **GitHub Actions** — CI/CD
- **Render.com** — первичный деплой
- **Sentry** — мониторинг ошибок

---

## Структура проекта

```
pair-album/
├── app/
│   ├── main.py                    # FastAPI app, lifespan, роутеры
│   ├── config.py                  # Pydantic Settings
│   ├── core/                      # security, rate_limit, storage, exceptions
│   ├── db/
│   │   ├── base.py
│   │   ├── session.py
│   │   └── models/                # user, album, subscription, payments, support
│   ├── api/
│   │   ├── deps.py                # get_current_user, require_admin, require_plan
│   │   └── v1/                    # auth, users, albums, uploads, billing, admin
│   ├── services/                  # бизнес-логика (auth, album, payment, oauth, email)
│   ├── tasks/                     # ARQ: billing cron, notifications
│   └── schemas/                   # Pydantic-схемы запросов/ответов
├── alembic/
├── templates/                     # Jinja2: landing, pricing, privacy, terms, cookies
├── static/
│   ├── css/
│   ├── js/                        # app.js, editor.js, pricing.js
│   ├── img/
│   ├── stickers/
│   │   ├── free/
│   │   └── premium/
│   └── uploads/                   # dev only
├── tests/
├── docker/
│   ├── Dockerfile
│   └── docker-compose.yml
├── scripts/
│   ├── create_admin.py
│   └── seed_stickers.py
├── .env.example
├── pyproject.toml
└── README.md
```

**Правило:** `api/` — только HTTP-валидация. Вся логика — в `services/`. БД — в `db/models/`. Pydantic — в `schemas/`.

---

## Схема БД

Подробная ER-диаграмма — в `docs/db-schema.md`. Кратко:

| Таблица | Назначение |
|---|---|
| `users` | Аккаунты: email/password или OAuth, план (free/pro), флаг админа |
| `albums` | Альбомы: title, owner, pages_json (JSONB) |
| `album_members` | Кто в каком альбоме (role: owner/editor/viewer) |
| `subscriptions` | Подписки Pro: status, payment_method_id, период |
| `payments` | История платежей ЮKassa + идемпотентность вебхуков |
| `support_tickets` | Тикеты техподдержки |

Ключевые решения:
- UUID вместо SERIAL (приватность)
- `email` и `password_hash` nullable (OAuth-only юзеры)
- `users.plan` — денормализованный флаг для быстрых проверок; `subscriptions` — история
- `payments.yookassa_payment_id UNIQUE` — защита от двойного зачисления

---

## Дорожная карта

Каждый этап — **работающий продукт**. Никаких «сначала всё сломаем, потом починим».

### Этап 0. Рефакторинг на модули *(2–3 дня)*
- [ ] Скелет папок и файлов
- [ ] Переход на SQLAlchemy async + Alembic
- [ ] Переход на PostgreSQL
- [ ] Разнос `app.py` на роутеры в `api/v1/`
- [ ] `config.py` с Pydantic Settings
- [ ] Smoke-тесты на auth и albums
- **Готово, когда:** старый функционал работает, код модульный

### Этап 1. Легитимность: лендинг + юр. документы *(2–3 дня)*
- [ ] Jinja2: `base.html`, `landing.html`
- [ ] Лендинг: hero, преимущества, «Почему нам доверять», превью, CTA
- [ ] `/privacy`, `/terms`, `/cookies`
- [ ] Чекбокс согласия на обработку ПДн (обязателен, не предустановлен)
- [ ] Cookie-баннер
- [ ] Роутинг: `/` → лендинг, `/app` → приложение
- [ ] `robots.txt`, `sitemap.xml`, OG-теги
- **Готово, когда:** можно показать знакомым

### Этап 2. Соцвход *(3–4 дня)*
- [ ] `fastapi-sso`
- [ ] Яндекс ID, VK ID (Google — опционально)
- [ ] Модель User: `oauth_provider`, `oauth_id`, `email`
- [ ] `/api/v1/auth/oauth/{provider}/login` и `/callback`
- [ ] Связывание аккаунтов по email
- [ ] Кнопки соцвхода на форме логина
- **Готово, когда:** вход через Яндекс/VK в один клик

### Этап 3. Тарифы и ЮKassa *(5–7 дней)*
- [ ] Модели `Subscription`, `Payment`
- [ ] `users.plan` (free/pro)
- [ ] Лимиты в бизнес-логике (free = 1 альбом)
- [ ] `/pricing` с тарифами
- [ ] `payment_service.py`: создание платежа с `save_payment_method: true`
- [ ] Вебхук `/api/v1/billing/webhook/yookassa` (валидация + идемпотентность)
- [ ] ARQ-крон: проверка истекающих, автоплатежи
- [ ] Обработка неуспешных списаний: grace-period 3 дня → downgrade
- [ ] Тестовый магазин ЮKassa
- ⚠️ **До старта:** активировать автоплатежи в проде у менеджера ЮKassa (1–2 нед)
- **Готово, когда:** можно оформить Pro, деньги списываются, автопродление работает

### Этап 4. Админка + Поддержка *(3–4 дня)*
- [ ] `users.is_admin` + CLI `create_admin.py`
- [ ] `/api/v1/admin/*` — только для админа
- [ ] `/admin`: статистика (всего/платных/бесплатных/новых за 7 дней), список пользователей, ручное продление, тикеты
- [ ] Форма поддержки `/support` + email-уведомления
- [ ] Модель `SupportTicket`
- [ ] Email-сервис (Яндекс 360 SMTP)
- **Готово, когда:** есть пульт управления продуктом

### Этап 5. Премиум-стикеры *(2 дня)*
- [ ] Структура `static/stickers/free/` и `premium/`
- [ ] Метаданные стикеров (JSON: id, файл, plan_required)
- [ ] Проверка плана в редакторе, замок на премиуме
- [ ] Модалка «Оформите Pro»
- [ ] Наборы: **OpenMoji** и **Twemoji** (CC-BY 4.0 — открытые лицензии, можно использовать бесплатно)
- **Готово, когда:** премиум-стикеры стимулируют подписку

### Этап 6. Продакшен *(3–5 дней)*
- [ ] PostgreSQL в проде
- [ ] Redis для rate-limit и ARQ
- [ ] Docker + docker-compose
- [ ] S3 (Yandex Object Storage) для uploads
- [ ] nginx + Let's Encrypt
- [ ] GitHub Actions: тесты + деплой
- [ ] Sentry
- [ ] Домен
- [ ] Ежедневные бэкапы БД → S3
- [ ] Аудит безопасности: `SECRET_KEY`, HTTPS, CORS, куки `Secure`+`HttpOnly`, валидация файлов
- [ ] ⚠️ **Уведомление Роскомнадзора** об обработке ПДн
- **Готово, когда:** продукт живёт на домене, держит нагрузку, ошибки ловятся

### Итого
Оценка: **~3–4 недели** плотной работы + 1–2 недели буфера (ЮKassa, документы ИП, домен).

---

## Быстрый старт (dev)

### Требования
- Python 3.12+
- Docker и docker-compose
- PostgreSQL 16 (через Docker)
- Redis 7 (через Docker)

### Запуск

```bash
# 1. Клонировать
git clone <repo-url>
cd pair-album

# 2. Скопировать env
cp .env.example .env
# отредактировать .env (SECRET_KEY и т.д.)

# 3. Поднять инфраструктуру
docker compose -f docker/docker-compose.yml up -d postgres redis

# 4. Установить зависимости (через uv или pip)
uv sync            # или: pip install -e .

# 5. Миграции
alembic upgrade head

# 6. Создать админа (опционально)
python -m scripts.create_admin

# 7. Запустить app
uvicorn app.main:app --reload --port 8000

# 8. Запустить воркер (в отдельном терминале, для задач)
arq app.tasks.worker.WorkerSettings
```

Открыть: http://localhost:8000

---

## Переменные окружения

См. `.env.example`. Ключевые:

| Переменная | Назначение |
|---|---|
| `DATABASE_URL` | `postgresql+asyncpg://user:pass@host:5432/db` |
| `REDIS_URL` | `redis://localhost:6379/0` |
| `SECRET_KEY` | **Обязательно.** ≥32 символа. `python -c "import secrets; print(secrets.token_urlsafe(32))"` |
| `TOKEN_TTL_HOURS` | Время жизни JWT (по умолчанию 168 = 7 дней) |
| `BASE_URL` | Публичный адрес (для OAuth callback и ссылок в письмах) |
| `YOOKASSA_SHOP_ID` | ID магазина ЮKassa |
| `YOOKASSA_SECRET_KEY` | Секретный ключ ЮKassa |
| `YOOKASSA_RETURN_URL` | Куда вернуть после оплаты |
| `OAUTH_YANDEX_CLIENT_ID` / `_SECRET` | Ключи Яндекс ID |
| `OAUTH_VK_CLIENT_ID` / `_SECRET` | Ключи VK ID |
| `SMTP_HOST` / `_USER` / `_PASSWORD` | Яндекс 360 SMTP для писем |
| `S3_ENDPOINT` / `_ACCESS_KEY` / `_SECRET` / `_BUCKET` | Yandex Object Storage (prod) |
| `SENTRY_DSN` | DSN проекта в Sentry |
| `ENV` | `dev` / `prod` |

⚠️ **Никогда не коммитим `.env`.** Только `.env.example`.

---

## Тарифы

| | Free | Pro |
|---|---|---|
| Цена | 0 ₽ | **225 ₽/мес** |
| Альбомы | 1 | Безлимит |
| Страниц в альбоме | 10 | Безлимит |
| Стикеры | Базовые | Все + премиум |
| Загрузка фото | Стандарт (до 5 МБ) | HD (до 10 МБ) |
| Экспорт PDF | ✅ | ✅ |
| Поддержка | Email, 72 ч | Email, приоритет 24 ч |

**Логика:** 225 ₽ — цена ниже психологического порога «чашка кофе», покрывает хостинг и даёт запас на маркетинг.

---

## Юридические заметки (ИП, 152-ФЗ)

### Форма бизнеса: ИП
- Открыто ИП (УСН 6%, оклад).
- ЮKassa подключается к ИП.
- ⚠️ Для автоплатежей: **написать менеджеру ЮKassa** после регистрации магазина — запросить активацию рекуррентных платежей. Обычно 1–2 недели, могут попросить договор с типовой офертой.

### 152-ФЗ (персональные данные)
- Собираем: email, username, OAuth ID, IP, cookies.
- **Обязательно:** отдельный **чекбокс** на форме регистрации «Согласен на обработку ПДн» со ссылкой на Политику. Кнопка «Зарегистрироваться» неактивна без него.
- **Обязательно:** уведомление **Роскомнадзора** об обработке ПДн. Подаётся через [pd.rkn.gov.ru](https://pd.rkn.gov.ru). Бесплатно, 15 минут, лучше сделать до запуска.
- Политика конфиденциальности должна упоминать: что собираем, зачем, срок хранения, права субъекта (удаление, доступ).

### Cookies
- Если подключаешь Яндекс.Метрику или любую аналитику — **нужен cookie-баннер** с явным согласием. GA/Метрика без согласия — нарушение.
- Свои строго необходимые cookies (сессия) — не требуют согласия, но упоминать нужно.

### Оферта
- На странице `/terms` — Пользовательское соглашение с условиями подписки, оплаты, возврата.
- Для автоплатежей — отдельный пункт: «Оформляя Pro, вы соглашаетесь с ежемесячным автоматическим списанием 225 ₽ до отмены».

---

## Правила разработки

### Git
- Ветки: `main` (prod), `develop` (интеграция), `feature/*`
- Conventional Commits: `feat:`, `fix:`, `chore:`, `docs:`, `refactor:`, `test:`
- PR в `develop`, потом squash-merge в `main` при релизе

### Код
- **Ruff** для линтинга и форматирования
- **mypy** в strict для `services/` и `core/`
- pytest + httpx.AsyncClient для API-тестов
- Каждый сервис — с тестами. Без исключений.

### Архитектура
- **`api/`** — только валидация и вызов сервиса. Ноль бизнес-логики.
- **`services/`** — вся логика. Ноль импортов FastAPI.
- **`db/models/`** — SQLAlchemy модели. Отдельно от Pydantic.
- **`schemas/`** — Pydantic. Отдельно от SQLAlchemy.
- Миграции Alembic — обязательны при любом изменении схемы.

### Безопасность
- Все секреты — только в `.env` / env хостинга
- Пароли — PBKDF2 (200k) или Argon2id
- JWT TTL ≤ 7 дней
- Rate-limit на всё, что можно брутфорсить
- Загруженные файлы: проверка MIME + размер + UUID-имя
- HTTPS в проде — обязательно
- `Secure` + `HttpOnly` + `SameSite=Lax` на cookies

---

## Чек-лист перед продакшеном

### Технически
- [ ] PostgreSQL в проде (не SQLite)
- [ ] Redis для rate-limit и ARQ
- [ ] `SECRET_KEY` в env, не сгенерирован при старте
- [ ] HTTPS работает (Let's Encrypt / Render)
- [ ] Куки `Secure` + `HttpOnly`
- [ ] CORS ограничен своим доменом
- [ ] Sentry подключён
- [ ] Ежедневные бэкапы БД → S3
- [ ] `.env` не в git
- [ ] Rate-limit на login/register/unlock
- [ ] Валидация загрузок (MIME + размер)
- [ ] S3 для uploads (не локальная папка)

### Продукт
- [ ] Лендинг, `/pricing`, юр. страницы работают
- [ ] Чекбокс согласия на регистрации
- [ ] Cookie-баннер
- [ ] OAuth Яндекс + VK работают
- [ ] Оплата ЮKassa проходит
- [ ] Автоплатежи активированы у менеджера
- [ ] Админка видит статистику
- [ ] Форма поддержки отправляет email

### Юридически
- [ ] ИП открыто
- [ ] Уведомление Роскомнадзора подано
- [ ] Договор-оферта на `/terms`
- [ ] Политика конфиденциальности на `/privacy`
- [ ] Cookie-политика на `/cookies`

### Маркетинг
- [ ] Домен куплен
- [ ] OG-теги на лендинге
- [ ] `robots.txt` + `sitemap.xml`
- [ ] Метрика / GA (если решишь — после cookie-баннера)

---

## Полезные ссылки

- [FastAPI](https://fastapi.tiangolo.com/)
- [SQLAlchemy 2.0 async](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [Alembic](https://alembic.sqlalchemy.org/)
- [ARQ](https://arq-docs.helpmanual.io/)
- [fastapi-sso](https://github.com/tomasvotava/fastapi-sso)
- [ЮKassa Python SDK](https://github.com/yookassa/yookassa-sdk-python)
- [ЮKassa: автоплатежи](https://yookassa.ru/developers/payment-acceptance/scenario-extensions/recurring-payments)
- [Yandex Object Storage](https://cloud.yandex.ru/services/object-storage)
- [Роскомнадзор: уведомление об обработке ПДн](https://pd.rkn.gov.ru)
- [OpenMoji](https://openmoji.org/) / [Twemoji](https://twemoji.twitter.com/) — стикеры CC-BY 4.0