
import unittest

from types import SimpleNamespace
from unittest.mock import Mock, patch

from poke_env.battle import Move

from ganon_ai.survival import (
    ally_knockout_chance,
    ko_risk_before_action
)


class TestSurvivalCoordination(unittest.TestCase):

    def setUp(self):

        self.ally = SimpleNamespace(fainted=False)

        self.rival = SimpleNamespace(fainted=False)

        self.pokemon = SimpleNamespace(
            fainted=False,
            current_hp_fraction=1.0
        )

        self.move = Mock(spec=Move)
        self.move.base_power = 100

        self.order = SimpleNamespace(
            order=self.move,
            move_target=1
        )

        self.battle = SimpleNamespace(
            opponent_active_pokemon=[self.rival, None]
        )

    def test_ally_knockout(self):

        with patch(
            "ganon_ai.survival.knockout_before_attack",
            return_value=0.8
        ):

            chance = ally_knockout_chance(
                self.battle,
                self.ally,
                self.order,
                self.rival,
                0
            )

            self.assertAlmostEqual(chance, 0.8)

    def test_wrong_target(self):

        self.order.move_target = 2

        chance = ally_knockout_chance(
            self.battle,
            self.ally,
            self.order,
            self.rival,
            0
        )

        self.assertAlmostEqual(chance, 0.0)

    def test_fainted_ally(self):

        self.ally.fainted = True

        chance = ally_knockout_chance(
            self.battle,
            self.ally,
            self.order,
            self.rival,
            0
        )

        self.assertAlmostEqual(chance, 0.0)

    def test_status_move(self):

        self.move.base_power = 0

        chance = ally_knockout_chance(
            self.battle,
            self.ally,
            self.order,
            self.rival,
            0
        )

        self.assertAlmostEqual(chance, 0.0)

    def test_coordinated_survival(self):

        with patch(
            "ganon_ai.survival.effective_priority",
            return_value=0
        ), patch(
            "ganon_ai.survival.rival_threat",
            return_value=(1.2, 0.8)
        ), patch(
            "ganon_ai.survival.knockout_before_attack",
            return_value=0.75
        ):

            risk = ko_risk_before_action(
                self.battle,
                self.pokemon,
                self.move,
                self.ally,
                self.order
            )

            self.assertAlmostEqual(risk, 0.2)


if __name__ == "__main__":
    unittest.main()
