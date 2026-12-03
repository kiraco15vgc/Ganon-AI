
import unittest
from types import SimpleNamespace

from poke_env.battle import Field, SideCondition, Status
from ganon_ai.speed import effective_speed, acts_first


class TestSpeed(unittest.TestCase):

    def setUp(self):

        self.pokemon = SimpleNamespace(
            stats={"spe": 100},
            boosts={"spe": 0},
            item=None,
            ability=None,
            status=None
        )

        self.rival = SimpleNamespace(
            stats={"spe": 150},
            boosts={"spe": 0},
            item=None,
            ability=None,
            status=None
        )

        self.battle = SimpleNamespace(
            side_conditions={},
            opponent_side_conditions={},
            fields={}
        )

    def test_normal_speed(self):

        self.assertEqual(
            acts_first(
                self.battle, self.pokemon, self.rival
            ), 0.0
        )

    def test_tailwind(self):

        self.battle.side_conditions[
            SideCondition.TAILWIND
        ] = 1

        self.assertEqual(
            effective_speed(self.pokemon, self.battle),
            200
        )

    def test_paralysis(self):

        self.pokemon.status = Status.PAR

        self.assertEqual(
            effective_speed(self.pokemon, self.battle),
            50
        )

    def test_trick_room(self):

        self.battle.fields[Field.TRICK_ROOM] = 1

        self.assertEqual(
            acts_first(
                self.battle, self.pokemon, self.rival
            ), 1.0
        )

    def test_priority(self):

        self.assertEqual(
            acts_first(
                self.battle, self.pokemon, self.rival,
                move_priority=1
            ), 1.0
        )

    def test_choice_scarf(self):

        self.pokemon.item = "choicescarf"

        self.assertEqual(
            effective_speed(self.pokemon, self.battle),
            150
        )

    def test_speed_boost(self):

        self.pokemon.boosts["spe"] = 2

        self.assertEqual(
            effective_speed(self.pokemon, self.battle),
            200
        )
        
    def test_speed_reduction(self):

        self.pokemon.boosts["spe"] = -2

        self.assertEqual(
            effective_speed(self.pokemon, self.battle),
            50
        )
    def test_speed_tie(self):

        self.pokemon.stats["spe"] = 150

        self.assertEqual(
            acts_first(
                self.battle, self.pokemon, self.rival
            ), 0.5
        )


if __name__ == "__main__":
    unittest.main()
