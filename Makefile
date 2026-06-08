include .env
export

# Variables
PYTHON = python3
UV = uv
PYTEST = pytest
APP_SERVICE = app

.PHONY: setup up down stop logs clean migrate-create migrate-up migrate-down reset-db rebuild-app test test-rag test-emb test-model test-mock test-mock-local

# Полный запуск проекта с нуля
setup:
	@echo "Остановка и удаление старых томов..."
	docker compose down -v
	@echo "Запуск сборки и контейнеров..."
	docker compose up -d --build
	@echo "Ожидание готовности БД..."
	sleep 5
	@echo "Применение миграций..."
	$(MAKE) migrate-up
	@echo "Проект запущен. Базы созданы, таблицы на месте. API доступно по адресу: http://localhost:${APP_PORT}"

# Создание новой миграции (использование: make migrate-create msg="add_users_table")
migrate-create:
	docker compose exec $(APP_SERVICE) uv run alembic revision --autogenerate -m "$(msg)"

# Применение существующих миграций
migrate-up:
	docker compose exec $(APP_SERVICE) uv run alembic upgrade head

# Откат последней миграции
migrate-down:
	docker compose exec $(APP_SERVICE) uv run alembic downgrade -1

up:
	docker compose up -d
	@echo "Проект запущен. API доступно по адресу: http://localhost:${APP_PORT}"  # FixME

down:
	docker compose down

stop:
	docker compose stop

logs:
	docker compose logs -f $(APP_SERVICE)

# Сброс БД и перезапуск
reset-db:
	docker compose stop $(APP_SERVICE) db
	docker compose rm -f $(APP_SERVICE) db
	docker volume rm $$(docker volume ls -q | grep postgres_data) || true
	$(MAKE) setup

# Пересборка только сервиса приложения (БД не трогается)
rebuild-app:
	@echo "Остановка и пересборка сервиса приложения..."
	docker compose stop $(APP_SERVICE)
	docker compose build $(APP_SERVICE)
	docker compose up -d $(APP_SERVICE)
	@echo "Сервис пересобран и запущен. API доступно по адресу: http://localhost:${APP_PORT}"

# Тесты внутри контейнера
test:
	docker compose exec $(APP_SERVICE) uv run $(PYTEST)

test-rag:
	docker compose exec $(APP_SERVICE) uv run $(PYTEST) tests/test_rag_service.py

test-emb:
	docker compose exec $(APP_SERVICE) uv run $(PYTEST) tests/test_embedding_service.py

test-model:
	docker compose exec $(APP_SERVICE) uv run $(PYTEST) tests/test_embedding_model.py

# Тест mock embedding сервиса
test-mock:
	docker compose exec $(APP_SERVICE) uv run $(PYTEST) tests/test_mock_embedding.py -v

# Тест mock embedding локально с демо-скриптом
test-mock-local:
	USE_MOCK_EMBEDDING=true uv run python scripts/test_mock_embedding.py

# Локальная очистка
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache
