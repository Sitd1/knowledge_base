# 📚 Knowledge Base PMO

RAG-based knowledge base система для PMO (Project Management Office) с REST API и Telegram ботом.

## 🎯 Возможности

### REST API
- 📤 **Загрузка документов** - поддержка множества форматов (.docx, .pdf, .xlsx, .pptx, .vsdx, .mpp)
- 💬 **Вопросы к базе знаний** - RAG-based поиск и генерация ответов
- 📁 **Управление Streams** - организация по потокам проектов
- 📂 **Управление Stages** - стадии проектов
- 🔍 **Векторный поиск** - на основе embeddings (OpenAI/MockEmbedding)

### Telegram Bot
- 💬 **Вопросы-ответы** - просто отправьте текстовое сообщение
- 📤 **Загрузка документов** - отправьте файл боту
- 📁 **Управление структурой** - CRUD операции со Streams и Stages
- 🎛️ **Интерактивный интерфейс** - inline клавиатуры и многошаговые диалоги

## 🏗️ Архитектура

```
├── src/
│   ├── api/              # REST API (FastAPI)
│   │   └── v1/
│   │       ├── knowledge.py    # Загрузка документов
│   │       ├── chat.py         # Вопросы-ответы
│   │       └── streams.py      # Управление структурой
│   ├── tg_api/           # Telegram Bot (aiogram 3.x)
│   │   ├── bot.py
│   │   └── handlers.py
│   ├── core/
│   │   ├── use_cases/    # Бизнес-логика (Use Cases)
│   │   │   ├── documents/
│   │   │   └── search/
│   │   ├── parsers/      # Парсеры документов
│   │   └── entities/     # Доменные сущности
│   ├── services/         # Сервисы (RAG, Embeddings, Vector Store)
│   ├── database/         # БД (SQLAlchemy, PostgreSQL + pgvector)
│   └── schemas/          # Pydantic модели
├── tests/                # Тесты (pytest)
├── migrations/           # Alembic миграции
└── data_example/         # Примеры документов
```

### Технологический стек

**Backend:**
- **FastAPI** - REST API
- **aiogram 3.x** - Telegram Bot
- **SQLAlchemy 2.0** - ORM
- **PostgreSQL + pgvector** - База данных с векторным поиском
- **Alembic** - Миграции БД

**AI/ML:**
- **OpenAI API** - Embeddings и LLM (GPT-4)
- **LangChain** - RAG pipeline
- **Sentence Transformers** - Локальные embeddings (опционально)

**Инфраструктура:**
- **Docker** - Контейнеризация
- **Docker Compose** - Оркестрация
- **uv** - Управление зависимостями

## 🚀 Быстрый старт

### Требования

- Python 3.13+
- PostgreSQL 15+ с расширением pgvector
- Docker и Docker Compose (опционально)
- OpenAI API ключ (или использовать MockEmbedding)

### 1. Клонирование репозитория

```bash
git clone <repository_url>
cd knowledge_base_pmo
```

### 2. Настройка окружения

Создайте `.env` файл на основе `.env.example`:

```bash
cp .env.example .env
```

Отредактируйте `.env`:

```env
# Database
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password
POSTGRES_DB=knowledge_base_pmo

# OpenAI
OPENAI_API_KEY=sk-...  # Ваш ключ OpenAI
OPENAI_MODEL=gpt-4
OPENAI_EMBEDDING_MODEL=text-embedding-3-small

# Application
APP_HOST=0.0.0.0
APP_PORT=8000

# Telegram Bot
TG_BOT_TOKEN=123456:ABC-DEF...  # Получите у @BotFather
DEFAULT_STREAM_NAME=Telegram
DEFAULT_STAGE_NAME=Auto
DEFAULT_PROJECT_NAME=Common

# Embedding Service
USE_MOCK_EMBEDDING=false  # true для тестирования без OpenAI
```

### 3. Запуск с Docker Compose (рекомендуется)

```bash
# Запуск всех сервисов
docker-compose up -d

# Применение миграций
docker-compose exec app alembic upgrade head

# Просмотр логов
docker-compose logs -f app
```

### 4. Локальный запуск (без Docker)

```bash
# Установка зависимостей
uv sync

# Применение миграций
uv run alembic upgrade head

# Запуск приложения
uv run python -m src.main
```

Приложение будет доступно:
- REST API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Health check: http://localhost:8000/health

## 📖 Использование

### REST API

#### Загрузка документа

```bash
curl -X POST "http://localhost:8000/api/v1/knowledge/upload" \
  -F "file=@document.docx" \
  -F "stream_name=Digital" \
  -F "stage_name=Exploration" \
  -F "project_name=MyProject" \
  -F 'meta_info={"author": "John Doe"}'
```

#### Задать вопрос

```bash
curl -X POST "http://localhost:8000/api/v1/chat/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": "Какие основные задачи в проекте?"}'
```

#### Управление Streams

```bash
# Получить список streams
curl http://localhost:8000/api/v1/streams

# Создать stream
curl -X POST http://localhost:8000/api/v1/streams \
  -H "Content-Type: application/json" \
  -d '{"stream_name": "Digital"}'

# Удалить stream
curl -X DELETE http://localhost:8000/api/v1/streams/1
```

#### Управление Stages

```bash
# Получить stages для stream
curl http://localhost:8000/api/v1/streams/1/stages

# Создать stage
curl -X POST http://localhost:8000/api/v1/streams/1/stages \
  -H "Content-Type: application/json" \
  -d '{"stage_name": "Exploration"}'

# Удалить stage
curl -X DELETE http://localhost:8000/api/v1/streams/1/stages/1
```

### Telegram Bot

Полное руководство по Telegram боту: [TELEGRAM_BOT_GUIDE.md](./TELEGRAM_BOT_GUIDE.md)

**Основные команды:**
- `/start` - Запустить бота
- `/menu` - Показать главное меню
- `/help` - Справка

**Функционал:**
1. Отправьте текстовое сообщение - получите ответ на вопрос
2. Отправьте файл - он будет добавлен в базу знаний
3. Используйте меню для управления Streams и Stages

## 🧪 Тестирование

```bash
# Запуск всех тестов
uv run pytest

# Тесты с покрытием
uv run pytest --cov=src --cov-report=html

# Конкретный тест
uv run pytest tests/test_telegram_handlers.py -v

# Тесты с выводом print
uv run pytest -s
```

## 🗄️ База данных

### Структура

- **streams** - потоки проектов
- **stages** - стадии проектов
- **projects** - проекты (опционально)
- **documents** - документы с метаданными
- **document_chunks** - чанки документов с embeddings (pgvector)

### Миграции

```bash
# Создать новую миграцию
uv run alembic revision --autogenerate -m "Description"

# Применить миграции
uv run alembic upgrade head

# Откат последней миграции
uv run alembic downgrade -1

# История миграций
uv run alembic history
```

## 📊 Мониторинг и логи

Логи сохраняются в `logs/`:
- `logs/app.log` - основные логи приложения
- `logs/error.log` - только ошибки

Конфигурация логирования: `logging_config.yaml`

## 🔧 Разработка

### Code Style

Проект использует:
- Type hints (Python 3.13)
- Async/await для асинхронных операций
- Clean Architecture принципы
- Use Cases для бизнес-логики
- Repository pattern для доступа к данным

### Добавление нового парсера

1. Создайте класс в `src/core/parsers/`:
```python
class MyParser(BaseParser):
    def parse(self, file_content: bytes) -> str:
        # Логика парсинга
        return text
```

2. Добавьте в фабрику `src/core/parser_factory.py`:
```python
".myext": MyParser()
```

### Добавление нового Use Case

1. Создайте в `src/core/use_cases/`:
```python
class MyUseCase:
    async def execute(self, input_data: MyInput) -> MyOutput:
        # Бизнес-логика
        pass
```

2. Добавьте в фабрику `src/core/use_case_factory.py`
3. Используйте в API и Telegram handlers

## 🐛 Troubleshooting

### База данных не доступна
```bash
# Проверьте статус PostgreSQL
docker-compose ps

# Перезапустите сервисы
docker-compose restart postgres
```

### Ошибка pgvector
```sql
-- Подключитесь к БД и создайте расширение
CREATE EXTENSION IF NOT EXISTS vector;
```

### Telegram бот не отвечает
- Проверьте `TG_BOT_TOKEN` в `.env`
- Убедитесь, что приложение запущено
- Проверьте логи: `tail -f logs/app.log`

### Ошибка OpenAI API
- Проверьте `OPENAI_API_KEY` в `.env`
- Проверьте баланс API ключа
- Используйте `USE_MOCK_EMBEDDING=true` для тестирования

## 📝 TODO / Roadmap

- [ ] Поддержка нескольких LLM провайдеров (Anthropic, local LLMs)
- [ ] Поддержка нескольких языков (мультиязычность)
- [ ] Web UI для управления
- [ ] Продвинутые фильтры поиска
- [ ] Статистика и аналитика
- [ ] Экспорт результатов
- [ ] Batch загрузка документов
- [ ] OCR для изображений
- [ ] Персональные настройки пользователей в TG боте

## 📄 Лицензия

[Укажите лицензию]

## 🤝 Контакты

[Укажите контактную информацию]

## 📚 Дополнительная документация

- [Telegram Bot Guide](./TELEGRAM_BOT_GUIDE.md) - Детальное руководство по Telegram боту
- [Migration Summary](./MIGRATION_SUMMARY.md) - История миграций БД
- [API Documentation](http://localhost:8000/docs) - Swagger UI (после запуска)
