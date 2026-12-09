import unittest

from scoring import calculate_score, get_match_level


class ScoringTests(unittest.TestCase):
    def test_weighted_score_uses_specification_weights(self):
        self.assertEqual(calculate_score([5, 4, 3, 2, 1]), 3.4)

    def test_levels_cover_specification_boundaries(self):
        cases = (
            (1, "Низький"),
            (1.8, "Нижче середнього"),
            (2.6, "Середній"),
            (3.4, "Високий"),
            (4.2, "Дуже високий"),
            (5, "Дуже високий"),
        )
        for score, expected in cases:
            with self.subTest(score=score):
                self.assertEqual(get_match_level(score), expected)

    def test_invalid_ratings_are_rejected(self):
        for scores in ([1, 2], [1, 2, 3, 4, 6], [1, 2, 3, 4, True]):
            with self.subTest(scores=scores):
                with self.assertRaises(ValueError):
                    calculate_score(scores)

    def test_invalid_total_score_is_rejected(self):
        with self.assertRaises(ValueError):
            get_match_level(5.01)


if __name__ == "__main__":
    unittest.main()
