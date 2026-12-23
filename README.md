# AI Task Manager — задачи с AI-помощью

[![CI](https://github.com/martyshauskasmatvey-prog/ai-task-manager/actions/workflows/ci.yml/badge.svg)](.github/workflows/ci.yml)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)

![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

Менеджер задач, где AI-помощник (локальный эвристический движок, готовый к подключению LLM)
автоматически разбивает задачи на подзадачи, оценивает приоритет и трудозатраты.

## Возможности

- ✨ **AI-декомпозиция**: подзадачи + приоритет + оценка часов (кнопка «AI-разбор» / auto-анализ при создании).
- 📋 Канбан по статусам: `todo / in_progress / done` с фильтрами и счётчиками.
- ✅ Чекбоксы подзадач с прогрессом выполнения.
- 💾 **SQLite** хранилище, `/api/stats` для дашборда.

## Скриншот

![AI Task Manager — задачи с AI-разбором и подзадачами](docs/screenshot.png)

## Запуск

**Windows (одной командой):** `start-dev.cmd` (поднимет API + Web).

**Вручную:**

```bash
# Backend
cd backend
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

Откройте http://localhost:5173 (API: http://localhost:8000/docs).

## Тесты

```bash
cd backend
python -m unittest discover -s tests -v
```

## Roadmap

- [ ] Подключение реального LLM (Ollama/OpenAI-compatible) вместо эвристик.
- [ ] Drag-and-drop канбан и сроки задач.
- [ ] Авторизация и командные рабочие пространства.

## Лицензия

[MIT](LICENSE).
