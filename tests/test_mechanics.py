
import unittest
from types import SimpleNamespace

from poke_env.battle import PokemonType, Field, Effect

from ganon_ai.mechanics import ability_immunity
from ganon_ai.mechanics import defensive_multiplier


class TestMechanics(unittest.TestCase):

    def setUp(self):

        self.attacker = SimpleNamespace(
            ability=None,
            fainted=False
        )

        self.defender = SimpleNamespace(
            ability=None,
            item=None,
            effects={},
            fainted=False,
            damage_multiplier=lambda move_type: 2.0
        )

        self.battle = SimpleNamespace(
            fields={},
            all_active_pokemons=[
                self.attacker,
                self.defender
            ]
        )

    def test_levitate(self):

        self.defender.ability = "levitate"

        self.assertTrue(
            ability_immunity(
                self.attacker,
                self.defender,
                PokemonType.GROUND
            )
        )

    def test_water_absorb(self):

        self.defender.ability = "waterabsorb"

        self.assertTrue(
            ability_immunity(
                self.attacker,
                self.defender,
                PokemonType.WATER
            )
        )

    def test_storm_drain(self):

        self.defender.ability = "stormdrain"

        self.assertTrue(
            ability_immunity(
                self.attacker,
                self.defender,
                PokemonType.WATER
            )
        )

    def test_flash_fire(self):

        self.defender.ability = "flashfire"

        self.assertTrue(
            ability_immunity(
                self.attacker,
                self.defender,
                PokemonType.FIRE
            )
        )

    def test_lightning_rod(self):

        self.defender.ability = "lightningrod"

        self.assertTrue(
            ability_immunity(
                self.attacker,
                self.defender,
                PokemonType.ELECTRIC
            )
        )

    def test_wrong_type(self):

        self.defender.ability = "levitate"

        self.assertFalse(
            ability_immunity(
                self.attacker,
                self.defender,
                PokemonType.WATER
            )
        )

    def test_mold_breaker(self):

        self.attacker.ability = "moldbreaker"
        self.defender.ability = "levitate"

        self.assertFalse(
            ability_immunity(
                self.attacker,
                self.defender,
                PokemonType.GROUND
            )
        )

    def test_gravity(self):

        self.defender.ability = "levitate"
        self.battle.fields[Field.GRAVITY] = 1

        self.assertFalse(
            ability_immunity(
                self.attacker,
                self.defender,
                PokemonType.GROUND,
                self.battle
            )
        )

    def test_gastro_acid(self):

        self.defender.ability = "levitate"
        self.defender.effects[Effect.GASTRO_ACID] = 1

        self.assertFalse(
            ability_immunity(
                self.attacker,
                self.defender,
                PokemonType.GROUND
            )
        )

    def test_defensive_multiplier(self):

        self.defender.ability = "waterabsorb"

        self.assertEqual(
            defensive_multiplier(
                self.attacker,
                self.defender,
                PokemonType.WATER
            ),
            0.0
        )


if __name__ == "__main__":
    unittest.main()
