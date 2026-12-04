
import unittest

from types import SimpleNamespace
from unittest.mock import patch

from poke_env.battle import Target

from ganon_ai.survival import (
    ko_risk_from_threats,
    target_probability,
    survival_factor
)


class TestSurvival(unittest.TestCase):

    def test_no_threats(self):
        risk = ko_risk_from_threats(1.0, [])
        self.assertAlmostEqual(risk, 0.0)

    def test_non_lethal_attack(self):
        threats = [(0.5, 1.0)]
        risk = ko_risk_from_threats(1.0, threats)
        self.assertAlmostEqual(risk, 0.0)

    def test_guaranteed_ko(self):
        threats = [(1.2, 1.0)]
        risk = ko_risk_from_threats(1.0, threats)
        self.assertAlmostEqual(risk, 1.0)

    def test_possible_ko(self):
        threats = [(1.2, 0.5)]
        risk = ko_risk_from_threats(1.0, threats)
        self.assertAlmostEqual(risk, 0.5)

    def test_combined_ko(self):
        threats = [(0.6, 0.5), (0.6, 0.5)]
        risk = ko_risk_from_threats(1.0, threats)
        self.assertAlmostEqual(risk, 0.25)

    def test_two_lethal_attacks(self):
        threats = [(1.2, 0.5), (1.2, 0.5)]
        risk = ko_risk_from_threats(1.0, threats)
        self.assertAlmostEqual(risk, 0.75)

    def test_attack_after_action(self):
        threats = [(1.5, 0.0)]
        risk = ko_risk_from_threats(1.0, threats)
        self.assertAlmostEqual(risk, 0.0)

    def create_battle(self, count):
        return SimpleNamespace(
            active_pokemon=[
                SimpleNamespace(fainted=False)
                for _ in range(count)
            ]
        )

    def test_single_target(self):
        battle = self.create_battle(2)
        move = SimpleNamespace(target=Target.NORMAL)

        self.assertAlmostEqual(
            target_probability(battle, move), 0.5
        )

    def test_spread_target(self):
        battle = self.create_battle(2)
        move = SimpleNamespace(
            target=Target.ALL_ADJACENT_FOES
        )

        self.assertAlmostEqual(
            target_probability(battle, move), 1.0
        )

    def test_self_target(self):
        battle = self.create_battle(2)
        move = SimpleNamespace(target=Target.SELF)

        self.assertAlmostEqual(
            target_probability(battle, move), 0.0
        )

    def test_only_one_pokemon(self):
        battle = self.create_battle(1)
        move = SimpleNamespace(target=Target.NORMAL)

        self.assertAlmostEqual(
            target_probability(battle, move), 1.0
        )

    def check_survival(self, risk, expected):

        with patch(
            "ganon_ai.survival.ko_risk_before_action",
            return_value=risk
        ):
            result = survival_factor(None, None, None)
            self.assertAlmostEqual(result, expected)

    def test_safe_action(self):
        self.check_survival(0.0, 1.0)

    def test_medium_risk(self):
        self.check_survival(0.5, 0.85)

    def test_maximum_risk(self):
        self.check_survival(1.0, 0.70)


if __name__ == "__main__":
    unittest.main()
