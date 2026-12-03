
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from ganon_ai.tactical import knockout_probability
from ganon_ai.tactical import knockout_before_attack


class TestTactical(unittest.TestCase):

    def test_guaranteed_knockout(self):

        self.assertEqual(
            knockout_probability(0.8, 0.95, 0.7),
            1.0
        )

    def test_impossible_knockout(self):

        self.assertEqual(
            knockout_probability(0.3, 0.5, 0.8),
            0.0
        )

    def test_possible_knockout(self):

        self.assertAlmostEqual(
            knockout_probability(0.6, 0.8, 0.7),
            0.5
        )

    def test_fixed_damage(self):

        self.assertEqual(
            knockout_probability(0.5, 0.5, 0.5),
            1.0
        )

    @patch("ganon_ai.tactical.acts_first", return_value=1.0)
    @patch("ganon_ai.tactical.damage_range",
           return_value=(0.8, 1.0))
    def test_faster_knockout(self, damage, speed):

        rival = SimpleNamespace(
            fainted=False,
            current_hp_fraction=0.7,
            moves={}
        )

        move = SimpleNamespace(
            base_power=100,
            priority=0,
            accuracy=1.0
        )

        self.assertEqual(
            knockout_before_attack(
                None, None, rival, move
            ),
            1.0
        )

    @patch("ganon_ai.tactical.acts_first", return_value=0.0)
    @patch("ganon_ai.tactical.damage_range",
           return_value=(0.8, 1.0))
    def test_slower_knockout(self, damage, speed):

        rival = SimpleNamespace(
            fainted=False,
            current_hp_fraction=0.7,
            moves={}
        )

        move = SimpleNamespace(
            base_power=100,
            priority=0,
            accuracy=1.0
        )

        self.assertEqual(
            knockout_before_attack(
                None, None, rival, move
            ),
            0.0
        )

    @patch("ganon_ai.tactical.acts_first", return_value=1.0)
    @patch("ganon_ai.tactical.damage_range",
           return_value=(0.8, 1.0))
    def test_accuracy(self, damage, speed):

        rival = SimpleNamespace(
            fainted=False,
            current_hp_fraction=0.7,
            moves={}
        )

        move = SimpleNamespace(
            base_power=100,
            priority=0,
            accuracy=0.8
        )

        self.assertAlmostEqual(
            knockout_before_attack(
                None, None, rival, move
            ),
            0.8
        )


if __name__ == "__main__":
    unittest.main()
