"""Weighted scoring rules for matching game mechanics to learning content."""

from collections.abc import Sequence


CRITERIA = (
    ("Навчальна мета", 0.30),
    ("Тип діяльності", 0.25),
    ("Складність", 0.15),
    ("Мотиваційний потенціал", 0.15),
    ("Практична доцільність", 0.15),
)


def calculate_score(scores: Sequence[int]) -> float:
    """Return a weighted score from five integer ratings in the range 1–5."""
    if len(scores) != len(CRITERIA):
        raise ValueError(f"Потрібно вказати рівно {len(CRITERIA)} оцінок.")
    if any(type(score) is not int or not 1 <= score <= 5 for score in scores):
        raise ValueError("Кожна оцінка має бути цілим числом від 1 до 5.")
    return round(sum(score * weight for score, (_, weight) in zip(scores, CRITERIA)), 2)


def get_match_level(score: float) -> str:
    """Map a weighted score to the level defined in the technical specification."""
    if not 1 <= score <= 5:
        raise ValueError("Загальна оцінка має бути в межах від 1 до 5.")
    if score < 1.80:
        return "Низький"
    if score < 2.60:
        return "Нижче середнього"
    if score < 3.40:
        return "Середній"
    if score < 4.20:
        return "Високий"
    return "Дуже високий"
