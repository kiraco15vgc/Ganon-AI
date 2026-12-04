
import unittest

from types import SimpleNamespace
from unittest.mock import patch

from poke_env.battle import PokemonType, SideCondition

from ganon_ai.switches import (
    switch_offensive_value,
    entry_hazard_damage,
    switch_entry_value,
    switch_preservation_value,
    repeated_switch_value
)


class TestSwitches(unittest.TestCase):

    def setUp(self):

        self.current = SimpleNamespace(
            fainted=False,
            current_hp_fraction=0.8,
            moves={"attack": None}
        )

        self.replacement = SimpleNamespace(
            fainted=False,
            current_hp_fraction=1.0,
            moves={"attack": None},
            types=(PokemonType.FIRE,),
            damage_multiplier=lambda move_type: 2.0
        )

        self.battle = SimpleNamespace(
            turn=5,
            fields={},
            side_conditions={}
        )

        self.opponents = []

    def test_better_offensive_matchup(self):

        with patch(
            "ganon_ai.switches.offensive_pressure",
            side_effect=[0.2, 0.8]
        ):

            value = switch_offensive_value(
                self.current,
                self.replacement,
                self.opponents,
                self.battle
            )

            self.assertAlmostEqual(value, 0.45)

    def test_worse_offensive_matchup(self):

        with patch(
            "ganon_ai.switches.offensive_pressure",
            side_effect=[0.8, 0.2]
        ):

            value = switch_offensive_value(
                self.current,
                self.replacement,
                self.opponents,
                self.battle
            )

            self.assertAlmostEqual(value, -0.45)

    def hazard_damage(self, item=None, ability=None):

        with patch(
            "ganon_ai.switches.active_item",
            return_value=item
        ), patch(
            "ganon_ai.switches.active_ability",
            return_value=ability
        ), patch("ganon_ai.fields.active_ability", return_value=ability), patch("ganon_ai.items.active_item", return_value=item):

            return entry_hazard_damage(
                self.replacement,
                self.battle
            )

    def test_no_hazards(self):

        self.assertAlmostEqual(
            self.hazard_damage(), 0.0
        )

    def test_stealth_rock(self):

        self.battle.side_conditions = {
            SideCondition.STEALTH_ROCK: 1
        }

        self.assertAlmostEqual(
            self.hazard_damage(), 0.25
        )

    def test_three_spikes_layers(self):

        self.battle.side_conditions = {
            SideCondition.SPIKES: 3
        }

        self.assertAlmostEqual(
            self.hazard_damage(), 0.25
        )

    def test_levitate(self):

        self.battle.side_conditions = {
            SideCondition.SPIKES: 3
        }

        self.assertAlmostEqual(
            self.hazard_damage(ability="levitate"),
            0.0
        )

    def test_heavy_duty_boots(self):

        self.battle.side_conditions = {
            SideCondition.STEALTH_ROCK: 1,
            SideCondition.SPIKES: 3
        }

        self.assertAlmostEqual(
            self.hazard_damage(item="heavydutyboots"),
            0.0
        )

    def test_magic_guard(self):

        self.battle.side_conditions = {
            SideCondition.STEALTH_ROCK: 1
        }

        self.assertAlmostEqual(
            self.hazard_damage(ability="magicguard"),
            0.0
        )

    def test_lethal_entry(self):

        self.replacement.current_hp_fraction = 0.2

        with patch(
            "ganon_ai.switches.entry_hazard_damage",
            return_value=0.25
        ):

            value = switch_entry_value(
                self.replacement,
                self.battle
            )

            self.assertAlmostEqual(value, -5.0)

    def test_safe_preservation(self):

        with patch(
            "ganon_ai.switches.incoming_damage",
            side_effect=[0.9, 0.2]
        ), patch(
            "ganon_ai.switches.entry_hazard_damage",
            return_value=0.0
        ):

            value = switch_preservation_value(
                self.current,
                self.replacement,
                self.opponents,
                self.battle
            )

            self.assertAlmostEqual(value, 0.48)

    def test_unsafe_replacement(self):

        with patch(
            "ganon_ai.switches.incoming_damage",
            side_effect=[0.9, 1.2]
        ), patch(
            "ganon_ai.switches.entry_hazard_damage",
            return_value=0.0
        ):

            value = switch_preservation_value(
                self.current,
                self.replacement,
                self.opponents,
                self.battle
            )

            self.assertAlmostEqual(value, 0.0)

    def test_repeated_switch(self):

        previous = (
            4, self.replacement, self.current
        )

        with patch(
            "ganon_ai.switches.danger_level",
            side_effect=[0.5, 0.4]
        ):

            value = repeated_switch_value(
                self.current,
                self.replacement,
                self.opponents,
                self.battle,
                previous
            )

            self.assertAlmostEqual(value, -0.75)

    def test_emergency_switch(self):

        previous = (
            4, self.replacement, self.current
        )

        with patch(
            "ganon_ai.switches.danger_level",
            side_effect=[1.5, 0.2]
        ):

            value = repeated_switch_value(
                self.current,
                self.replacement,
                self.opponents,
                self.battle,
                previous
            )

            self.assertAlmostEqual(value, 0.0)


if __name__ == "__main__":
    unittest.main()
