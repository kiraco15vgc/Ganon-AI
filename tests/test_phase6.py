"""Offline regression tests using real poke-env 0.17 battle objects."""
import logging
import unittest
import numpy as np
from poke_env.battle import DoubleBattle, Field, Move, Pokemon, PokemonType as T, Weather, SideCondition
from poke_env.player.battle_order import SingleBattleOrder
from ganon_ai.agent import GanonPlayer
from ganon_ai.damage import damage_range
from ganon_ai.fields import grounded, terrain_damage_modifier, terrain_status_blocked, terrain_residual, terrain_move
from ganon_ai.weather import current_weather, weather_damage_modifier, weather_defense_modifier, weather_move, weather_residual, weather_healing
from ganon_ai.items import effective_accuracy
from ganon_ai.mechanics import priority_blocked, defensive_multiplier
from ganon_ai.speed import acts_first
from ganon_ai.strategy import estimated_hit


def fixture():
    battle = DoubleBattle('offline-phase6', 'Ganon', logging.getLogger('phase6'), 9)
    battle.player_role = 'p1'
    for side, species in [('p1', ['Charizard', 'Pikachu']), ('p2', ['Venusaur', 'Blastoise'])]:
        for slot, name in zip('ab', species):
            mon = Pokemon(9, species=name)
            mon.set_hp_status('100/100')
            mon._active = True  # fixture only; 0.17 active setter recurses
            getattr(battle, '_team' if side == 'p1' else '_opponent_team')[f'{side}: {name}'] = mon
            getattr(battle, '_active_pokemon' if side == 'p1' else '_opponent_active_pokemon')[side+slot] = mon
    return battle


class TestPhase6(unittest.TestCase):
    def setUp(self):
        self.b = fixture()
        self.fire, self.electric = self.b.active_pokemon
        self.grass, self.water = self.b.opponent_active_pokemon
        self.agent = object.__new__(GanonPlayer)
        for attr in ['contextual_moves', 'contextual_switches', 'tactical_enabled', 'coordination_enabled', 'survival_enabled', 'switch_matchup_enabled']:
            setattr(self.agent, attr, True)
        self.agent.recent_switches = {}

    def test_sun_and_rain(self):
        self.b.weather[Weather.SUNNYDAY] = 1
        self.assertEqual(weather_damage_modifier(T.FIRE, self.b), 1.5)
        self.assertEqual(weather_damage_modifier(T.WATER, self.b), .5)
        self.b.weather.clear(); self.b.weather[Weather.RAINDANCE] = 1
        self.assertEqual(weather_damage_modifier(T.WATER, self.b), 1.5)
        self.assertEqual(weather_damage_modifier(T.FIRE, self.b), .5)

    def test_weatherball(self):
        self.b.weather[Weather.RAINDANCE] = 1
        self.assertEqual(weather_move(self.fire,T.NORMAL,50,'weatherball',self.b),(T.WATER,100))

    def test_sand_residual_and_defense(self):
        self.b.weather[Weather.SANDSTORM] = 1
        rock = Pokemon(9,species='Tyranitar')
        self.assertEqual(weather_defense_modifier(rock,False,self.b),1.5)
        self.assertEqual(weather_residual(rock,self.b),0)
        self.assertEqual(weather_residual(self.fire,self.b),1/16)
        self.fire.item='safetygoggles'
        self.assertEqual(weather_residual(self.fire,self.b),0)

    def test_snow_defense(self):
        self.b.weather[Weather.SNOW] = 1
        ice = Pokemon(9,species='Abomasnow')
        self.assertEqual(weather_defense_modifier(ice,True,self.b),1.5)
        self.assertEqual(weather_defense_modifier(ice,False,self.b),1)

    def test_weather_healing(self):
        self.b.weather[Weather.SUNNYDAY] = 1
        self.assertAlmostEqual(weather_healing(self.fire,'synthesis',self.b),2/3)
        self.b.weather.clear(); self.b.weather[Weather.RAINDANCE] = 1
        self.assertEqual(weather_healing(self.fire,'synthesis',self.b),.25)
        self.grass.ability='dryskin'
        self.assertEqual(weather_residual(self.grass,self.b),-1/8)

    def test_weather_accuracy(self):
        self.b.weather[Weather.RAINDANCE] = 1
        self.assertEqual(effective_accuracy(self.electric,self.water,Move('thunder',9),self.b),1)
        self.b.weather.clear(); self.b.weather[Weather.SUNNYDAY] = 1
        self.assertAlmostEqual(effective_accuracy(self.electric,self.water,Move('thunder',9),self.b),.5)

    def test_cloud_nine_preserves_weather(self):
        move = Move('flamethrower',9)
        normal = damage_range(self.b,self.fire,self.grass,move)
        self.b.weather[Weather.SUNNYDAY] = 1
        self.water.ability='cloudnine'
        self.assertIsNone(current_weather(self.b))
        self.assertEqual(damage_range(self.b,self.fire,self.grass,move),normal)
        self.assertIn(Weather.SUNNYDAY,self.b.weather)

    def test_electric_terrain(self):
        self.b.fields[Field.ELECTRIC_TERRAIN]=1
        self.assertEqual(terrain_damage_modifier(self.electric,self.water,T.ELECTRIC,'thunderbolt',self.b),1.3)
        self.assertEqual(terrain_damage_modifier(self.fire,self.water,T.ELECTRIC,'thunderbolt',self.b),1)
        self.assertTrue(terrain_status_blocked(self.water,'SLP',self.b))
        self.assertFalse(terrain_status_blocked(self.fire,'SLP',self.b))

    def test_misty_terrain(self):
        self.b.fields[Field.MISTY_TERRAIN]=1
        self.assertEqual(terrain_damage_modifier(self.fire,self.water,T.DRAGON,'dragonpulse',self.b),.5)
        self.assertTrue(terrain_status_blocked(self.water,'BRN',self.b))

    def test_grassy_terrain(self):
        self.b.fields[Field.GRASSY_TERRAIN]=1
        self.assertEqual(terrain_residual(self.grass,self.b),-1/16)
        self.assertEqual(terrain_damage_modifier(self.grass,self.water,T.GROUND,'earthquake',self.b),.5)
        self.assertEqual(terrain_move(self.grass,T.NORMAL,50,'terrainpulse',self.b),(T.GRASS,100))

    def test_psychic_priority(self):
        self.b.fields[Field.PSYCHIC_TERRAIN]=1
        self.assertTrue(priority_blocked(self.electric,self.water,Move('quickattack',9),self.b))
        self.assertFalse(priority_blocked(self.water,self.fire,Move('aquajet',9),self.b))

    def test_grounding(self):
        self.assertFalse(grounded(self.fire,self.b))
        self.b.fields[Field.GRAVITY]=1
        self.assertTrue(grounded(self.fire,self.b))
        self.assertGreater(defensive_multiplier(self.water,self.fire,T.GROUND,self.b,'earthquake'),0)

    def test_tailwind_correct_side(self):
        self.fire.stats['spe']=100; self.water.stats['spe']=75
        self.b.opponent_side_conditions[SideCondition.TAILWIND]=1
        self.assertEqual(acts_first(self.b,self.water,self.fire),1)
        self.assertEqual(acts_first(self.b,self.fire,self.water),0)

    def test_support_scoring_no_damage(self):
        self.fire.set_hp_status('50/100')
        features=self.agent.evaluate_order(self.b,SingleBattleOrder(Move('recover',9)),0)
        self.assertGreater(features[3],0)
        boost=self.agent.evaluate_order(self.b,SingleBattleOrder(Move('swordsdance',9)),0)
        self.assertGreater(boost[9],0)

    def test_damage_features_and_friendly_fire(self):
        move=Move('flamethrower',9)
        f=self.agent.evaluate_order(self.b,SingleBattleOrder(move,move_target=1),0)
        self.assertGreater(f[0],0)
        f=self.agent.evaluate_order(self.b,SingleBattleOrder(move,move_target=-2),0)
        self.assertLessEqual(f[0],0)
        self.assertGreater(f[2],0)

    def test_estimate_weather_integration(self):
        neutral=estimated_hit(self.fire,self.grass,T.FIRE,90,False,self.b,'flamethrower')
        self.b.weather[Weather.SUNNYDAY]=1
        sun=estimated_hit(self.fire,self.grass,T.FIRE,90,False,self.b,'flamethrower')
        self.assertAlmostEqual(sun/neutral,1.5)

    def test_joint_decision(self):
        from poke_env.player.battle_order import DoubleBattleOrder
        self.agent.history={}
        self.agent.weights=np.array([5,.9,-2,.6,.5,1.3,-.3,0,.3,.3,.4])
        self.agent.temperature=.5
        self.agent.debug_switches=False
        self.b._available_moves=[[Move(x,9) for x in ('flamethrower','protect','sunnyday','tailwind')],
                                 [Move(x,9) for x in ('thunderbolt','protect','electricterrain','helpinghand')]]
        self.b.weather[Weather.RAINDANCE]=1
        self.b.fields[Field.ELECTRIC_TERRAIN]=1
        result=self.agent.choose_move(self.b)
        self.assertIn(result.message,[order.message for order in DoubleBattleOrder.join_orders(*self.b.valid_orders)])
        self.assertTrue(np.isfinite(self.agent.history[self.b.battle_tag][0][0]).all())

if __name__ == '__main__':
    unittest.main()
