import unittest

from sqlalchemy.exc import IntegrityError

from db import (
    create_database_engine,
    get_assessment_details,
    initialize_database,
    list_assessments,
    list_components,
    list_educational_content,
    remove_component,
    save_assessment,
    save_educational_content,
)


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_database_engine("sqlite://")
        initialize_database(self.engine)

    def tearDown(self):
        self.engine.dispose()

    def test_initial_data_and_assessment_history_are_persisted(self):
        components = list_components(self.engine)
        content = list_educational_content(self.engine)
        self.assertEqual(len(components), 8)
        self.assertGreaterEqual(len(content), 5)

        assessment_id, results = save_assessment(
            self.engine,
            content[0]["id"],
            {components[0]["id"]: [5, 4, 3, 2, 1]},
        )

        self.assertEqual(results[0]["weighted_score"], 3.4)
        history = list_assessments(self.engine)
        self.assertEqual(history[0]["id"], assessment_id)
        details = get_assessment_details(self.engine, assessment_id)
        self.assertEqual(len(details), 1)
        self.assertEqual(details[0]["weighted_score"], 3.4)

    def test_assessed_component_cannot_be_deleted(self):
        component = list_components(self.engine)[0]
        content = list_educational_content(self.engine)[0]
        save_assessment(self.engine, content["id"], {component["id"]: [3, 3, 3, 3, 3]})

        with self.assertRaises(IntegrityError):
            remove_component(self.engine, component["id"])

    def test_educational_content_can_be_added_and_edited(self):
        values = {
            "discipline": "Нова дисципліна",
            "topic": "Нова тема",
            "description": "Опис",
            "activity_type": "Практика",
            "difficulty": 2,
            "learning_goal": "Мета",
        }
        save_educational_content(self.engine, values)
        item = next(
            row
            for row in list_educational_content(self.engine)
            if row["topic"] == "Нова тема"
        )
        values["topic"] = "Оновлена тема"
        save_educational_content(self.engine, values, item["id"])
        self.assertTrue(
            any(row["topic"] == "Оновлена тема" for row in list_educational_content(self.engine))
        )


if __name__ == "__main__":
    unittest.main()
