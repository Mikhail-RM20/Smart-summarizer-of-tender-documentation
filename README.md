# Smart Summarizer of Tender Documentation

Сервис для автоматического извлечения структурированных данных из тендерной документации (PDF) с помощью LLM (Claude via ClaudeHub).

## Описание

Приложение принимает PDF-файл с информацией о государственной закупке, сохраняет его на диск и в базу данных, отправляет на анализ нейросети (Claude), парсит JSON-ответ и возвращает клиенту структурированные данные: сумму контракта, сроки выполнения, ключевые требования к исполнителю и перечень штрафов/пеней.

-------------------------------------------------------------------------------------------------------------------------------------------------------------------

## Логика решения

### 1. Постановка задачи
Необходимо автоматизировать рутинный процесс чтения тендерной документации (сотни страниц PDF) и извлечения из неё ключевых параметров: цены, сроков, требований к подрядчику и штрафных санкций. Решение строится вокруг REST API на FastAPI с асинхронной обработкой.

### 2. Архитектурные решения
- **FastAPI** — обеспечивает высокопроизводительный асинхронный веб-интерфейс и автоматическую валидацию через Pydantic.
- **SQLAlchemy 2.0 (async)** — ORM для работы с PostgreSQL. Используются `Mapped` / `mapped_column` (новый стиль декларации), связи `relationship` с `selectinload` для жадной загрузки штрафов.
- **ClaudeHub API** — прокси для Anthropic API. PDF кодируется в base64 и передаётся как документ в запросе к модели `claude-opus-4.8`.
- **Логирование** — централизованный `dictConfig` пишет структурированные логи в файл `information_work.log` с уровнем `DEBUG`.

### 3. Промпт-инжиниринг
System prompt строго фиксирует JSON-схему ответа. Даже если Claude оборачивает ответ в markdown-блок (```json...```), сервис очищает его через `str.split()` перед `json.loads()`, что делает парсинг устойчивым к «галлюцинациям» форматирования.

### 4. Обработка ошибок
- Отсутствие `API_KEY_ANTHROPIC` → `ValueError` → HTTP 500.
- Невалидный JSON от AI → логируется сырой ответ (первые 500 символов), raise.
- Ошибка записи на диск / БД → `rollback()` и возврат `False` / raise.
- Неверное расширение файла → мягкий ответ `TenderOut(result=False)` без исключения.

-------------------------------------------------------------------------------------------------------------------------------------------------------------------

## Алгоритм работы

### Эндпоинт `POST /add/tenders`

```text
┌─────────────────────────────────────┐
│  Клиент отправляет PDF (multipart)  │
└───────────────┬─────────────────────┘
                │
                ▼
┌─────────────────────────────────────┐
│  1. Валидация расширения файла      │
│     • Должно быть .pdf              │
│     • Файл: route_get_tender.py     │
└───────────────┬─────────────────────┘
                │
                ▼
┌─────────────────────────────────────┐
│  2. Сохранение файла                │
│     add_info_tender()               │
│     • Пишем на диск                 │
│     • Пишем метаданные в БД         │
│     • Возвращаем ORM-объект         │
│     Файл: add_original_info_tender  │
└───────────────┬─────────────────────┘
                │
                ▼
┌─────────────────────────────────────┐
│  3. AI-анализ документа             │
│     get_information_on_tender()     │
│     • Читаем PDF → base64           │
│     • Формируем system prompt       │
│     • Отправляем в Claude           │
│     • Чистим markdown из ответа     │
│     • Парсим JSON                   │
│     Файл: get_information_on_tender │
│           _with_help_ai.py          │
└───────────────┬─────────────────────┘
                │
                ▼
┌─────────────────────────────────────┐
│  4. Сохранение результата AI        │
│     • ReadyInformation (сумма,      │
│       сроки, требования)            │
│     • Fines (штрафы, пени)          │
│     • Связь one-to-many             │
└───────────────┬─────────────────────┘
                │
                ▼
┌─────────────────────────────────────┐
│  5. Формирование ответа клиенту     │
│     information_on_tender()         │
│     • Джойним штрафы из БД          │
│     • Формируем JSON                │
│     • Отдаём результат              │
│     Файл: tender_return_info.py     │
└─────────────────────────────────────┘


-------------------------------------------------------------------------------------------------------------------------------------------------------------------

## Модели данных

 - InformationOriginalFile — оригинальный PDF (имя, путь). Связь 1→1 с ReadyInformation.
 - ReadyInformation — результат AI-анализа (сумма, сроки, требования). Связь 1→∞ с Fines.
 - Fines — отдельная таблица штрафов/пеней (тип, описание, сумма, условие).

-------------------------------------------------------------------------------------------------------------------------------------------------------------------

## Технологический стек

    | Компонент | Технология |
    |-----------|------------|
    | Язык | Python 3.13 |
    | Веб-фреймворк | FastAPI |
    | ORM | SQLAlchemy 2.0 (асинхронный) |
    | База данных | PostgreSQL 15 |
    | AI / LLM | OpenAI-compatible API (GPT-4 / аналог) |
    | HTTP-клиент | httpx |
    | Контейнеризация | Docker, Docker Compose |
    | Шаблонизатор | Jinja2 |
    | Линтер / форматтер | Ruff |
    | Валидация | Pydantic v2 |

-------------------------------------------------------------------------------------------------------------------------------------------------------------------
## Структура проекта.

    ├── database/              # Модели SQLAlchemy, сессии, миграции
    ├── main_directory/        # Точка входа (main.py)
    ├── routes/                # Роуты FastAPI
    ├── pydantic_schemas/      # Pydantic-модели
    ├── templates/             # HTML-шаблоны (Jinja2)
    ├── docker-compose.yml     # Оркестрация контейнеров
    ├── Dockerfile             # Сборка образа FastAPI
    ├── requirements.txt       # Зависимости Python
    ├── pyproject.toml         # Настройки Ruff
    ├── .env                   # Переменные окружения (не в git)
    └── README.md              # Документация

-------------------------------------------------------------------------------------------------------------------------------------------------------------------
## Зависимости проекта

aiohappyeyeballs==2.6.1
aiohttp==3.12.15
aiosignal==1.4.0
annotated-doc==0.0.5
annotated-types==0.8.0
anthropic==0.124.0
anyio==4.14.2
argon2-cffi==25.1.0
argon2-cffi-bindings==25.1.0
arrow==1.4.0
asttokens==3.0.1
async-lru==2.1.0
asyncpg==0.31.0
attrs==25.3.0
babel==2.18.0
beautifulsoup4==4.14.3
black==26.5.1
bleach==6.3.0
blinker==1.9.0
certifi==2026.7.22
cffi==2.0.0
charset-normalizer==3.4.3
click==8.4.2
colorama==0.4.6
comm==0.2.3
debugpy==1.8.20
decorator==5.2.1
defusedxml==0.7.1
distro==1.9.0
docker==7.1.0
docstring_parser==0.18.0
dotenv==0.9.9
executing==2.2.1
fastapi==0.141.1
fastjsonschema==2.21.2
flake8==7.3.0
Flask==3.1.2
fqdn==1.5.1
frozenlist==1.7.0
greenlet==3.5.5
gunicorn==25.3.0
h11==0.16.0
httpcore==1.0.9
httpx==0.28.1
idna==3.19
iniconfig==2.1.0
ipykernel==7.2.0
ipython==9.10.0
ipython_pygments_lexers==1.1.1
isoduration==20.11.0
isort==8.0.1
itsdangerous==2.2.0
jedi==0.19.2
Jinja2==3.1.6
jiter==0.16.0
json5==0.13.0
jsonpointer==3.0.0
jsonschema==4.26.0
jsonschema-specifications==2025.9.1
jupyter-events==0.12.0
jupyter-lsp==2.3.0
jupyter_client==8.8.0
jupyter_core==5.9.1
jupyter_server==2.17.0
jupyter_server_terminals==0.5.4
jupyterlab==4.5.4
jupyterlab_pygments==0.3.0
jupyterlab_server==2.28.0
lark==1.3.1
MarkupSafe==3.0.2
matplotlib-inline==0.2.1
mccabe==0.7.0
mistune==3.2.0
multidict==6.6.4
mypy_extensions==1.1.0
nbclient==0.10.4
nbconvert==7.17.0
nbformat==5.10.4
nest-asyncio==1.6.0
notebook==7.5.3
notebook_shim==0.2.4
packaging==25.0
pandocfilters==1.5.1
parso==0.8.6
pathspec==1.1.1
platformdirs==4.9.1
pluggy==1.6.0
postgres==4.0
prometheus_client==0.24.1
prompt_toolkit==3.0.52
propcache==0.3.2
psutil==7.2.2
psycopg2==2.9.12
psycopg2-binary==2.9.12
psycopg2-pool==1.2
pure_eval==0.2.3
pycodestyle==2.14.0
pycparser==3.0
pydantic==2.13.4
pydantic_core==2.46.4
pyflakes==3.4.0
Pygments==2.19.2
PyPDF2==3.0.1
pyTelegramBotAPI==4.29.0
pytest==8.4.1
pytest-asyncio==1.4.0
python-dateutil==2.9.0.post0
python-dotenv==1.1.1
python-json-logger==4.0.0
python-multipart==0.0.32
pytokens==0.4.1
pywin32==311
pywinpty==3.0.3
PyYAML==6.0.3
pyzmq==27.1.0
referencing==0.37.0
requests==2.32.5
rfc3339-validator==0.1.4
rfc3986-validator==0.1.1
rfc3987-syntax==1.1.0
rpds-py==0.30.0
Send2Trash==2.1.0
setuptools==82.0.0
six==1.17.0
sniffio==1.3.1
soupsieve==2.8.3
SQLAlchemy==2.0.52
stack-data==0.6.3
starlette==1.6.0
tabulate==0.10.0
terminado==0.18.1
tinycss2==1.4.0
tornado==6.5.4
traitlets==5.14.3
typing-inspection==0.4.4
typing_extensions==4.16.0
tzdata==2025.3
uri-template==1.3.0
urllib3==2.5.0
uvicorn==0.52.4
wcwidth==0.6.0
webcolors==25.10.0
webencodings==0.5.1
websocket-client==1.9.0
Werkzeug==3.1.3
wheel==0.45.1
yarl==1.20.1

-------------------------------------------------------------------------------------------------------------------------------------------------------------------
## Структура проекта

    
    ├── main/
    │   └── main_file.py              # Точка входа, lifespan, подключение роутеров
    ├── database/
    │   ├── base.py                   # Асинхронный движок, SessionLocal, get_db
    │   └── models.py                 # ORM-модели: InformationOriginalFile, ReadyInformation, Fines
    ├── routes/
    │   └── route_get_tender.py       # Роутер POST /add/tenders
    ├── src/
    │   ├── add_original_info_tender.py      # Сервис сохранения файла
    │   ├── get_information_on_tender_with_help_ai.py  # Сервис AI-анализа
    │   └── tender_return_info.py            # Сервис формирования ответа из БД
    ├── schemas/
    │   └── pydantic_schemas.py       # Pydantic-схемы: TenderOut, TenderCreate
    ├── core/
    │   └── logger.py                 # dict_config логирования
    ├── tests/
    │   ├── conftest.py               # Фикстуры: async_engine, async_session, client
    │   ├── test_database.py          # Тесты моделей БД
    │   ├── test_routes.py            # Тесты эндпоинтов (с моками)
    │   └── test_services.py          # Тесты сервисного слоя
    ├── files_tenders/                # Директория для загруженных PDF
    ├── information_work.log          # Логи работы приложения
    ├── requirements.txt
    ├── .env.example
    ├── .gitignore
    ├── LICENSE                       # MIT License (EN/RU)
    └── README.md                     # Этот файл
-------------------------------------------------------------------------------------------------------------------------------------------------------------------
## Запуск проекта

# 1. Клонирование
    git clone https://github.com/Mikhail-RM20/Smart-summarizer-of-tender-documentation.git
    cd Smart-summarizer-of-tender-documentation
# 2. 
    Установленные Docker и Docker Compose.
    ## ВНИМАНИЕ: .env файл
    
    !!!Файл `.env` **не хранится в репозитории**, так как содержит персональные данные (пароли).!!!
    
    1. Создайте файл .env в корне проекта со следующим содержимым:
           API_KEY_ANTHROPIC="Ключ провайдера ClaudeHub(https://app.claudehub.fun)(российский прокси-шлюз к API Anthropic)"
           POSTGRES_USER="Ваш логин"
           POSTGRES_PASSWORD="Ваш пароль"
           POSTGRES_DB="smart_summarizer"
    
       2. Запустите контейнеры:
           1. docker compose up --build
                   После успешного запуска приложение будет доступно:
                           API: http://localhost:8001/
                           Swagger: http://localhost:8001/docs с подробным описанием работы эндпоинтов.
    
           2. Остановка контейнера производится командой: docker compose down
    
-------------------------------------------------------------------------------------------------------------------------------------------------------------------
## Лицензия
    Распространяется под лицензией MIT. Подробности в файле LICENSE.
