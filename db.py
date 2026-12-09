"""Database schema, initialization, seed data, and persistence operations."""

from collections.abc import Mapping, Sequence
from functools import lru_cache
import os

from sqlalchemy import (
    Column,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    UniqueConstraint,
    create_engine,
    delete,
    event,
    func,
    insert,
    select,
    update,
)
from sqlalchemy.engine import Engine

from scoring import calculate_score, get_match_level


metadata = MetaData()

game_components = Table(
    "GameComponents",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("name", String(120), nullable=False, unique=True),
    Column("category", String(80), nullable=False),
    Column("description", Text, nullable=False),
    Column("purpose", Text, nullable=False),
    Column("learning_effect", Text, nullable=False),
)

educational_content = Table(
    "EducationalContent",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("discipline", String(150), nullable=False),
    Column("topic", String(200), nullable=False),
    Column("description", Text, nullable=False),
    Column("activity_type", String(120), nullable=False),
    Column("difficulty", Integer, nullable=False),
    Column("learning_goal", Text, nullable=False),
    CheckConstraint("difficulty BETWEEN 1 AND 5", name="ck_content_difficulty"),
)

assessments = Table(
    "Assessments",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column(
        "educational_content_id",
        Integer,
        ForeignKey("EducationalContent.id", ondelete="RESTRICT"),
        nullable=False,
    ),
    Column("created_at", DateTime, nullable=False, server_default=func.current_timestamp()),
    Column("total_score", Float, nullable=False),
    Column("level", String(40), nullable=False),
)

assessment_details = Table(
    "AssessmentDetails",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column(
        "assessment_id",
        Integer,
        ForeignKey("Assessments.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column(
        "component_id",
        Integer,
        ForeignKey("GameComponents.id", ondelete="RESTRICT"),
        nullable=False,
    ),
    Column("goal_score", Integer, nullable=False),
    Column("activity_score", Integer, nullable=False),
    Column("difficulty_score", Integer, nullable=False),
    Column("motivation_score", Integer, nullable=False),
    Column("practicality_score", Integer, nullable=False),
    Column("weighted_score", Float, nullable=False),
    UniqueConstraint("assessment_id", "component_id", name="uq_assessment_component"),
    CheckConstraint(
        "goal_score BETWEEN 1 AND 5 AND activity_score BETWEEN 1 AND 5 "
        "AND difficulty_score BETWEEN 1 AND 5 AND motivation_score BETWEEN 1 AND 5 "
        "AND practicality_score BETWEEN 1 AND 5",
        name="ck_detail_scores",
    ),
)


_COMPONENT_SEED = (
    {
        "name": "Бали",
        "category": "Прогрес",
        "description": "Числові одиниці, що нараховуються за виконання навчальних дій.",
        "purpose": "Заохочувати регулярну роботу та фіксувати результат.",
        "learning_effect": "Надають швидкий зворотний зв'язок і роблять прогрес видимим.",
    },
    {
        "name": "Рівні",
        "category": "Прогрес",
        "description": "Етапи розвитку, які відкриваються після досягнення порогів прогресу.",
        "purpose": "Структурувати довготривале навчання на зрозумілі етапи.",
        "learning_effect": "Підтримують відчуття поступового опанування матеріалу.",
    },
    {
        "name": "Досягнення",
        "category": "Визнання",
        "description": "Відзнаки за конкретні результати або навчальні звички.",
        "purpose": "Визнавати важливі успіхи та послідовність у навчанні.",
        "learning_effect": "Підсилюють мотивацію та заохочують повторення корисних дій.",
    },
    {
        "name": "Квести",
        "category": "Виклики",
        "description": "Навчальні завдання, об'єднані метою, контекстом або сюжетом.",
        "purpose": "Спрямовувати виконання комплексу пов'язаних завдань.",
        "learning_effect": "Допомагають застосовувати знання у практичному контексті.",
    },
    {
        "name": "Рейтинги",
        "category": "Змагання",
        "description": "Порівняння результатів учасників або команд за визначеними правилами.",
        "purpose": "Додавати змагальний елемент до навчальної активності.",
        "learning_effect": "Можуть посилити залученість за умови доброзичливого використання.",
    },
    {
        "name": "Значки",
        "category": "Визнання",
        "description": "Візуальні символи за опановані навички або досягнуті цілі.",
        "purpose": "Позначати конкретні компетентності та навчальні віхи.",
        "learning_effect": "Роблять здобуті навички помітними та підтримують самооцінку.",
    },
    {
        "name": "Нагороди",
        "category": "Винагороди",
        "description": "Винагороди за виконання навчальних цілей або особливі зусилля.",
        "purpose": "Підтримувати інтерес до виконання завдань.",
        "learning_effect": "Заохочують досягнення визначених результатів навчання.",
    },
    {
        "name": "Індикатори прогресу",
        "category": "Зворотний зв'язок",
        "description": "Візуальне відображення виконаної та запланованої роботи.",
        "purpose": "Показувати поточний стан руху до навчальної мети.",
        "learning_effect": "Допомагають планувати роботу й помічати поступ.",
    },
)

_CONTENT_SEED = (
    ("Програмування", "Змінні та типи даних", "Оголошення змінних і робота з базовими типами.", "Практичне програмування", 1, "Навчитися оголошувати змінні та обирати відповідні типи даних."),
    ("Програмування", "Функції та параметри", "Створення функцій, передавання параметрів і повернення результатів.", "Практичне програмування", 2, "Розробляти повторно використовувані функції."),
    ("Бази даних", "Реляційна модель", "Таблиці, ключі та зв'язки у реляційних базах даних.", "Моделювання даних", 2, "Проєктувати структуру реляційної бази даних."),
    ("Бази даних", "SQL-запити", "Вибірка, фільтрація та об'єднання даних SQL-запитами.", "Практична робота з SQL", 3, "Формувати запити для отримання потрібних даних."),
    ("Вебтехнології", "Основи HTTP", "Клієнт-серверна взаємодія, запити та відповіді HTTP.", "Аналіз і практична робота", 2, "Пояснювати життєвий цикл HTTP-запиту."),
    ("Вебтехнології", "Створення REST API", "Ресурси, HTTP-методи та проєктування API.", "Проєктна діяльність", 4, "Проєктувати та реалізовувати REST API."),
    ("Алгоритми", "Сортування масивів", "Алгоритми сортування та оцінювання їх складності.", "Розв'язання задач", 3, "Порівнювати алгоритми сортування за складністю."),
    ("Алгоритми", "Структури даних", "Масиви, списки, стеки та черги.", "Практичне програмування", 3, "Обирати структуру даних відповідно до задачі."),
    ("Тестування програмного забезпечення", "Модульне тестування", "Перевірка окремих функцій і компонентів програми.", "Практичне тестування", 3, "Створювати модульні тести для програмного коду."),
    ("Тестування програмного забезпечення", "Тест-дизайн", "Класи еквівалентності, граничні значення та тестові сценарії.", "Аналіз і проєктування тестів", 4, "Розробляти ефективні тестові випадки."),
)


def create_database_engine(database_url: str) -> Engine:
    """Create an engine and enable SQLite foreign-key enforcement."""
    engine = create_engine(database_url, pool_pre_ping=True)
    if engine.dialect.name == "sqlite":
        @event.listens_for(engine, "connect")
        def _enable_sqlite_foreign_keys(connection, _record):
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    return engine


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    return create_database_engine(os.getenv("DATABASE_URL", "sqlite:///gameedu.db"))


def initialize_database(engine: Engine) -> None:
    metadata.create_all(engine)
    with engine.begin() as connection:
        if connection.execute(select(func.count()).select_from(game_components)).scalar_one() == 0:
            connection.execute(insert(game_components), list(_COMPONENT_SEED))
        if connection.execute(select(func.count()).select_from(educational_content)).scalar_one() == 0:
            content_rows = [
                {
                    "discipline": discipline,
                    "topic": topic,
                    "description": description,
                    "activity_type": activity,
                    "difficulty": difficulty,
                    "learning_goal": goal,
                }
                for discipline, topic, description, activity, difficulty, goal in _CONTENT_SEED
            ]
            connection.execute(insert(educational_content), content_rows)


def list_components(engine: Engine) -> list[dict]:
    with engine.connect() as connection:
        return [
            dict(row)
            for row in connection.execute(
                select(game_components).order_by(game_components.c.category, game_components.c.name)
            ).mappings()
        ]


def save_component(engine: Engine, values: Mapping, component_id: int | None = None) -> None:
    data = {
        key: str(values[key]).strip()
        for key in ("name", "category", "description", "purpose", "learning_effect")
    }
    if any(not value for value in data.values()):
        raise ValueError("Заповніть усі поля ігрового компонента.")
    with engine.begin() as connection:
        if component_id is None:
            connection.execute(insert(game_components).values(**data))
        else:
            result = connection.execute(
                update(game_components).where(game_components.c.id == component_id).values(**data)
            )
            if result.rowcount == 0:
                raise ValueError("Ігровий компонент не знайдено.")


def remove_component(engine: Engine, component_id: int) -> None:
    with engine.begin() as connection:
        result = connection.execute(
            delete(game_components).where(game_components.c.id == component_id)
        )
        if result.rowcount == 0:
            raise ValueError("Ігровий компонент не знайдено.")


def list_educational_content(engine: Engine) -> list[dict]:
    with engine.connect() as connection:
        return [
            dict(row)
            for row in connection.execute(
                select(educational_content).order_by(
                    educational_content.c.discipline, educational_content.c.topic
                )
            ).mappings()
        ]


def save_educational_content(
    engine: Engine, values: Mapping, content_id: int | None = None
) -> None:
    data = {
        key: str(values[key]).strip()
        for key in ("discipline", "topic", "description", "activity_type", "learning_goal")
    }
    if any(not value for value in data.values()):
        raise ValueError("Заповніть усі текстові поля навчального елемента.")
    difficulty = values["difficulty"]
    if type(difficulty) is not int or not 1 <= difficulty <= 5:
        raise ValueError("Складність має бути цілим числом від 1 до 5.")
    data["difficulty"] = difficulty
    with engine.begin() as connection:
        if content_id is None:
            connection.execute(insert(educational_content).values(**data))
        else:
            result = connection.execute(
                update(educational_content)
                .where(educational_content.c.id == content_id)
                .values(**data)
            )
            if result.rowcount == 0:
                raise ValueError("Навчальний елемент не знайдено.")


def save_assessment(
    engine: Engine, content_id: int, component_scores: Mapping[int, Sequence[int]]
) -> tuple[int, list[dict]]:
    if not component_scores:
        raise ValueError("Додайте щонайменше один ігровий компонент для оцінювання.")

    scored_components = []
    for component_id, scores in component_scores.items():
        score = calculate_score(scores)
        scored_components.append(
            {
                "component_id": component_id,
                "scores": list(scores),
                "weighted_score": score,
                "level": get_match_level(score),
            }
        )
    average_score = round(
        sum(item["weighted_score"] for item in scored_components) / len(scored_components), 2
    )
    with engine.begin() as connection:
        content_exists = connection.execute(
            select(educational_content.c.id).where(educational_content.c.id == content_id)
        ).first()
        if content_exists is None:
            raise ValueError("Навчальний елемент не знайдено.")
        assessment_id = connection.execute(
            insert(assessments).values(
                educational_content_id=content_id,
                total_score=average_score,
                level=get_match_level(average_score),
            )
        ).inserted_primary_key[0]
        for item in scored_components:
            goal, activity, difficulty, motivation, practicality = item["scores"]
            connection.execute(
                insert(assessment_details).values(
                    assessment_id=assessment_id,
                    component_id=item["component_id"],
                    goal_score=goal,
                    activity_score=activity,
                    difficulty_score=difficulty,
                    motivation_score=motivation,
                    practicality_score=practicality,
                    weighted_score=item["weighted_score"],
                )
            )
    return assessment_id, scored_components


def list_assessments(engine: Engine) -> list[dict]:
    statement = (
        select(
            assessments.c.id,
            assessments.c.created_at,
            assessments.c.total_score,
            assessments.c.level,
            educational_content.c.discipline,
            educational_content.c.topic,
        )
        .join(
            educational_content,
            educational_content.c.id == assessments.c.educational_content_id,
        )
        .order_by(assessments.c.created_at.desc(), assessments.c.id.desc())
    )
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(statement).mappings()]


def get_assessment_details(engine: Engine, assessment_id: int) -> list[dict]:
    statement = (
        select(
            game_components.c.name,
            game_components.c.category,
            assessment_details.c.goal_score,
            assessment_details.c.activity_score,
            assessment_details.c.difficulty_score,
            assessment_details.c.motivation_score,
            assessment_details.c.practicality_score,
            assessment_details.c.weighted_score,
        )
        .join(
            assessment_details,
            assessment_details.c.component_id == game_components.c.id,
        )
        .where(assessment_details.c.assessment_id == assessment_id)
        .order_by(assessment_details.c.weighted_score.desc(), game_components.c.name)
    )
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(statement).mappings()]


def get_statistics(engine: Engine) -> dict[str, int]:
    with engine.connect() as connection:
        return {
            "components": connection.execute(
                select(func.count()).select_from(game_components)
            ).scalar_one(),
            "content": connection.execute(
                select(func.count()).select_from(educational_content)
            ).scalar_one(),
            "assessments": connection.execute(
                select(func.count()).select_from(assessments)
            ).scalar_one(),
        }
