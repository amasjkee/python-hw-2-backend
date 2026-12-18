# Async Task Runner Backend (ДЗ 2 — Задача C)

Веб-сервис для асинхронного запуска вычислительных задач в фоновом режиме.

## Стек технологий
- **Python 3.12**
- **FastAPI** — REST API и фоновые задачи
- **Pydantic v2** — валидация входных параметров и результатов
- **SQLAlchemy 2.0 + SQLite** — ORM и хранение данных (паттерн Репозиторий)
- **ProcessPoolExecutor** — неблокирующее выполнение задач в отдельных процессах
- **Docker / Docker Compose** — контейнеризация с пробросом папки БД (`./data:/app/data`)

## Структура проекта
```text
├── app/
│   ├── auth.py            # Аутентификация и проверка Bearer-токена
│   ├── config.py          # Конфигурация путей и параметров
│   ├── database.py        # Подключение SQLAlchemy 2.0
│   ├── main.py            # Эндпоинты FastAPI
│   ├── models.py          # ORM-модели: User, AuthToken, TaskRun, TaskResult
│   ├── repositories.py    # Репозитории для работы с БД
│   ├── schemas.py         # Pydantic-схемы API
│   ├── worker.py          # Пул процессов для фоновых вычислений
│   └── tasks/
│       ├── registry.py    # Реестр задач и их схем
│       └── solvers.py     # Алгоритмы задач (dummy_compute, monte_carlo_pi)
├── scripts/
│   └── seed_db.py         # Скрипт первичного заполнения БД пользователями
├── client.py              # Интерактивный клиент (запускается на хосте)
├── Dockerfile
├── docker-compose.yaml
├── requirements.txt
└── requirements-client.txt
```

## Реализованные типы задач
1. **`dummy_compute`** — тестовая задача, выполняющая бесполезные вычисления в течение заданного количества секунд (`duration_seconds`). Сохраняет JSON-результат в БД и файл.
2. **`monte_carlo_pi`** — продолжительная задача (5+ секунд), оценивающая число π методом Монте-Карло (`samples`, `seed`). Сохраняет метрики в БД и подробный отчёт сходимости в текстовый файл.

## Запуск сервиса в Docker
```bash
docker compose up --build
```
При старте автоматически запускается `scripts/seed_db.py`, который создаёт таблицы в SQLite (`./data/app.db`) и добавляет пользователей:
- `alice` / `alice123`
- `bob` / `bob123`
- `admin` / `admin123`

Swagger-документация доступна по адресу: `http://localhost:8000/docs`.

## Запуск демонстрационного клиента (на хосте)
В отдельном терминале:
```bash
pip install -r requirements-client.txt
python client.py
```
Клиент позволяет авторизоваться, запустить сразу несколько задач без ожидания их завершения, проверить их статусы и скачать файлы с результатами.
