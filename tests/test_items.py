
import unittest
from types import SimpleNamespace

from ganon_ai.items import (
    offensive_item_modifier,
    defensive_item_modifier,
    item_damage_modifier,
    survival_item_modifier,
    recovery_after_damage,
    resistance_berry_modifier,
    status_berry_modifier,
    item_boost_value,
    effective_accuracy,
    secondary_effect_blocked,
    stat_drop_item_modifier,
    contact_damage_value,
    life_orb_cost,
    status_residual,
    item_disruption_value
)


class TestItems(unittest.TestCase):

    def setUp(self):

        self.attacker = SimpleNamespace(
            ability=None,
            item=None,
            effects={},
            boosts={},
            status=None,
            fainted=False,
            current_hp_fraction=1.0,
            types=[]
        )

        self.defender = SimpleNamespace(
            ability=None,
            item=None,
            effects={},
            boosts={},
            status=None,
            fainted=False,
            current_hp_fraction=1.0,
            species="porygon2",
            types=[]
        )

        self.move = SimpleNamespace(
            id="firepunch",
            base_power=75,
            accuracy=1.0,
            flags={"contact", "punch"},
            secondary=[],
            entry={},
            category=SimpleNamespace(
                name="PHYSICAL"
            )
        )

    def test_choice_band(self):

        self.attacker.item = "choiceband"

        self.assertEqual(
            offensive_item_modifier(
                self.attacker, True
            ), 1.5
        )

    def test_choice_specs(self):

        self.attacker.item = "choicespecs"

        self.assertEqual(
            offensive_item_modifier(
                self.attacker, False
            ), 1.5
        )

    def test_life_orb(self):

        self.attacker.item = "lifeorb"

        self.assertEqual(
            item_damage_modifier(
                self.attacker, 1
            ), 1.3
        )

    def test_assault_vest(self):

        self.defender.item = "assaultvest"

        self.assertEqual(
            defensive_item_modifier(
                self.defender, False
            ), 1.5
        )

    def test_eviolite(self):

        self.defender.item = "eviolite"

        self.assertEqual(
            defensive_item_modifier(
                self.defender, True
            ), 1.5
        )

    def test_focus_sash(self):

        self.defender.item = "focussash"

        self.assertEqual(
            survival_item_modifier(
                self.defender, self.move
            ), 0.0
        )

        self.defender.current_hp_fraction = 0.5

        self.assertEqual(
            survival_item_modifier(
                self.defender, self.move
            ), 1.0
        )

    def test_focus_band(self):

        self.defender.item = "focusband"

        self.assertEqual(
            survival_item_modifier(
                self.defender, self.move
            ), 0.9
        )

    def test_leftovers(self):

        self.defender.item = "leftovers"

        self.assertAlmostEqual(
            recovery_after_damage(
                self.defender, 0.3
            ), 1 / 16
        )

    def test_sitrus_berry(self):

        self.defender.item = "sitrusberry"

        self.assertAlmostEqual(
            recovery_after_damage(
                self.defender, 0.6
            ), 0.25
        )

    def test_resistance_berry(self):

        self.defender.item = "occaberry"

        fire = SimpleNamespace(name="FIRE")

        self.assertEqual(
            resistance_berry_modifier(
                self.defender, fire, 2.0
            ), 0.5
        )

    def test_ripen(self):

        self.defender.item = "occaberry"
        self.defender.ability = "ripen"

        fire = SimpleNamespace(name="FIRE")

        self.assertEqual(
            resistance_berry_modifier(
                self.defender, fire, 2.0
            ), 0.25
        )

    def test_lum_berry(self):

        self.defender.item = "lumberry"

        self.assertEqual(
            status_berry_modifier(
                self.defender, "BRN"
            ), 0.15
        )

    def test_weakness_policy(self):

        self.defender.item = "weaknesspolicy"

        self.assertAlmostEqual(
            item_boost_value(
                self.defender, 0.5, 2.0
            ), 2.0
        )

    def test_wide_lens(self):

        self.attacker.item = "widelens"
        self.move.accuracy = 0.7

        self.assertAlmostEqual(
            effective_accuracy(
                self.attacker,
                self.defender,
                self.move
            ), 0.77
        )

    def test_covert_cloak(self):

        self.defender.item = "covertcloak"

        self.assertTrue(
            secondary_effect_blocked(
                self.attacker,
                self.defender,
                self.move
            )
        )

    def test_clear_amulet(self):

        self.defender.item = "clearamulet"

        self.assertEqual(
            stat_drop_item_modifier(
                self.defender, "atk", -1
            ), 0
        )

    def test_white_herb(self):

        self.defender.item = "whiteherb"

        self.assertEqual(
            stat_drop_item_modifier(
                self.defender, "atk", -2
            ), 0
        )

    def test_rocky_helmet(self):

        self.defender.item = "rockyhelmet"

        self.assertAlmostEqual(
            contact_damage_value(
                self.attacker,
                self.defender,
                self.move
            ), 1 / 6
        )

    def test_magic_guard(self):

        self.attacker.item = "lifeorb"
        self.attacker.ability = "magicguard"

        self.assertEqual(
            life_orb_cost(
                self.attacker, self.move
            ), 0.0
        )

    def test_poison_heal(self):

        self.defender.ability = "poisonheal"

        self.defender.status = SimpleNamespace(
            name="TOX"
        )

        self.assertEqual(
            status_residual(
                self.defender
            ), -1 / 8
        )

    def test_knock_off(self):

        self.move.id = "knockoff"
        self.defender.item = "eviolite"

        self.assertAlmostEqual(
            item_disruption_value(
                self.attacker,
                self.defender,
                self.move,
                0.3
            ), 0.4
        )


if __name__ == "__main__":
    unittest.main()
