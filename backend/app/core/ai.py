"""AI-помощник: декомпозиция задач и оценка приоритета (локальный движок + опц. LLM API)."""

from __future__ import annotations

import re

PRIORITY_KEYWORDS = {
    "critical": ("срочно", "критич", "упал", "prod", "прод", "безопасн", "urgent", "critical", "outage", "security"),
    "high": ("баг", "ошибк", "релиз", "дедлайн", "клиент", "api", "миграц", "bug", "error", "release", "deadline"),
    "low": ("рефактор", "оформ", "документ", "идея", "cleanup", "refactor", "docs", "nice to have"),
}

DOMAIN_TEMPLATES: list[tuple[tuple[str, ...], list[str]]] = [
    (
        ("api", "бэкенд", "backend", "endpoint", "fastapi", "сервер"),
        [
            "Описать схему входных и выходных данных",
            "Реализовать эндпоинт и обработку ошибок",
            "Добавить валидацию и проверку прав доступа",
            "Написать unit/интеграционные тесты",
            "Обновить OpenAPI-документацию",
        ],
    ),
    (
        ("ui", "фронтенд", "frontend", "react", "интерфейс", "дизайн", "страниц"),
        [
            "Набросать структуру экрана и состояния (loading/empty/error)",
            "Сверстать компоненты и адаптивную сетку",
            "Подключить запросы к API",
            "Проверить доступность и мобильное отображение",
        ],
    ),
    (
        ("баг", "ошибк", "исправ", "fix", "bug", "error"),
        [
            "Воспроизвести проблему и зафиксировать шаги",
            "Найти корневую причину в логах/коде",
            "Внести минимальное исправление",
            "Добавить регрессионный тест",
        ],
    ),
    (
        ("релиз", "деплой", "deploy", "release", "ci", "docker"),
        [
            "Проверить зелёный статус тестов и сборки",
            "Обновить changelog и версию",
            "Подготовить конфиг/переменные окружения",
            "Выполнить деплой и smoke-проверку",
        ],
    ),
]


def estimate_priority(title: str, description: str = "") -> str:
    text = f"{title} {description}".lower()
    for level in ("critical", "high", "low"):
        if any(kw in text for kw in PRIORITY_KEYWORDS[level]):
            return level
    return "medium"


def estimate_hours(title: str, description: str = "", subtask_count: int = 3) -> float:
    text = f"{title} {description}".lower()
    base = 1.0 + subtask_count * 0.75
    if any(k in text for k in ("архитектур", "миграц", "перепис", "интеграц", "migration", "architecture")):
        base *= 1.6
    elif any(k in text for k in ("поправ", "опечат", "мелк", "typo", "small")):
        base = max(0.5, base * 0.5)
    return round(base, 1)


def decompose_task(title: str, description: str = "") -> dict:
    """Разбивает задачу на подзадачи и предлагает приоритет и оценку времени."""
    text = f"{title} {description}".lower()
    subtasks: list[str] | None = None

    # Если в описании есть пункты, используем их
    bullets = [
        re.sub(r"^[-*+\d.)\s]+", "", line).strip()
        for line in description.splitlines()
        if re.match(r"^\s*([-*+]|\d+[.)])\s+\S+", line)
    ]
    if len(bullets) >= 2:
        subtasks = bullets[:8]

    if subtasks is None:
        for keywords, steps in DOMAIN_TEMPLATES:
            if any(kw in text for kw in keywords):
                subtasks = list(steps)
                break

    if subtasks is None:
        short = title.strip() or "задачу"
        subtasks = [
            f"Уточнить требования и критерий готовности: «{short}»",
            "Подготовить черновую реализацию / план",
            "Выполнить основную работу",
            "Проверить результат и зафиксировать итоги",
        ]

    priority = estimate_priority(title, description)
    hours = estimate_hours(title, description, len(subtasks))
    return {
        "suggested_priority": priority,
        "estimated_hours": hours,
        "subtasks": subtasks,
        "provider": "local-heuristic",
    }
