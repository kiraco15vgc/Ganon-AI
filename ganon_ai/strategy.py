
from ganon_ai.mechanics import defensive_multiplier
from ganon_ai.mechanics import offensive_modifier
from ganon_ai.mechanics import defensive_modifier
from ganon_ai.mechanics import move_power_modifier
from ganon_ai.mechanics import effective_move_type
from ganon_ai.mechanics import stab_modifier
from ganon_ai.mechanics import critical_modifier
from ganon_ai.mechanics import ally_offensive_modifier
from ganon_ai.mechanics import ally_defensive_modifier
from ganon_ai.items import offensive_item_modifier
from ganon_ai.items import item_power_modifier
from ganon_ai.items import item_damage_modifier
from ganon_ai.items import defensive_item_modifier
from ganon_ai.items import recovery_after_damage
from ganon_ai.items import resistance_berry_modifier
from ganon_ai.mechanics import active_allies
from ganon_ai.items import status_residual
from ganon_ai.mechanics import active_ability
from ganon_ai.weather import (weather_move, weather_damage_modifier, weather_defense_modifier,
                              weather_attack_modifier, weather_residual)
from ganon_ai.fields import terrain_move, terrain_damage_modifier, terrain_residual, screen_modifier


def stat_multiplier(stage):

    if stage >= 0:
        return (2 + stage) / 2

    return 2 / (2 - stage)


def estimate_stat(pokemon, stat):

    known = (getattr(pokemon, "stats", None) or {}).get(stat)
    if known is not None and known > 0:
        return known if stat == "hp" else known * stat_multiplier(pokemon.boosts.get(stat, 0))
    if stat == "hp" and getattr(pokemon, "species", None) == "shedinja":
        return 1
    base = pokemon.base_stats[stat]
    level = pokemon.level

    if stat == "hp":
        return (2 * base + 31) * level // 100 + level + 10

    value = (2 * base + 31) * level // 100 + 5

    return value * stat_multiplier(
        pokemon.boosts.get(stat, 0)
    )



def estimated_hit(attacker, defender, move_type,
                  power, physical, battle=None,
                  move_id=None):

    move_type, type_bonus = effective_move_type(
        attacker, move_type, battle, move_id
    )

    move_type, power = weather_move(attacker, move_type, power, move_id, battle)
    move_type, power = terrain_move(attacker, move_type, power, move_id, battle)

    attack = estimate_stat(
        attacker, "atk" if physical else "spa"
    )

    defense = estimate_stat(
        defender, "def" if physical else "spd"
    )

    attack *= offensive_modifier(
        attacker, physical, battle
    )
    attack *= offensive_item_modifier(
        attacker, physical, battle
    )

    defense *= defensive_item_modifier(
        defender, physical, battle
    )
    attack *= ally_offensive_modifier(
        attacker, physical, battle, move_type
    )

    attack *= weather_attack_modifier(attacker, physical, battle)
    defense *= weather_defense_modifier(defender, physical, battle)

    power *= move_power_modifier(
        attacker,
        defender,
        move_type,
        power,
        battle,
        move_id
    )

    power *= type_bonus
    power *= item_power_modifier(
        attacker, physical, battle
    )

    stab = stab_modifier(
        attacker, move_type, battle
    )

    effectiveness = defensive_multiplier(
        attacker,
        defender,
        move_type,
        battle,
        move_id
    )

    damage = (
        (2 * attacker.level / 5 + 2)
        * power * attack / max(defense, 1)
        / 50 + 2
    )

    damage *= stab * effectiveness * 0.925
    damage *= weather_damage_modifier(move_type, battle, attacker, defender, move_id)
    damage *= terrain_damage_modifier(attacker, defender, move_type, move_id, battle)
    damage *= screen_modifier(attacker, defender, physical, battle, move_id)
    status = getattr(attacker.status, "name", None)

    ability = active_ability(attacker, battle)

    if physical and status == "BRN":

        if ability != "guts" and move_id != "facade":
            damage *= 0.5
    damage *= item_damage_modifier(
        attacker, effectiveness, battle
    )
    damage *= resistance_berry_modifier(
        defender,
        move_type,
        effectiveness,
        battle,
        [attacker] + active_allies(attacker, battle)
    )

    damage *= defensive_modifier(
        attacker,
        defender,
        move_type,
        physical,
        battle,
        move_id
    )

    damage *= critical_modifier(
        attacker, defender, battle, move_id
    )
    damage *= ally_defensive_modifier(
        attacker, defender, battle, move_id
    )

    return damage / max(
        estimate_stat(defender, "hp"), 1
    )



def incoming_damage(pokemon, opponents, battle=None):

    total = 0.0

    for rival in opponents:

        if rival is None or rival.fainted:
            continue

        possible = []

        for move in rival.moves.values():

            if move.base_power <= 0 or move.type is None:
                continue

            possible.append(
                estimated_hit(
                    rival,
                    pokemon,
                    move.type,
                    move.base_power,
                    move.category.name == "PHYSICAL",
                    battle,
                    move.id
                )
            )

        if not possible:

            for move_type in rival.types:

                if move_type is None:
                    continue

                for physical in (True, False):

                    possible.append(
                        estimated_hit(
                            rival, pokemon,
                            move_type, 80, physical,
                            battle
                        )
                    )

        total += max(possible, default=0.0)

    return total




def danger_level(pokemon, opponents, battle=None):

    damage = incoming_damage(
        pokemon, opponents, battle
    )

    hp = max(pokemon.current_hp_fraction, 0.01)

    if damage >= hp:
        return damage / hp

    recovery = recovery_after_damage(
        pokemon, damage, battle, opponents
    )

    residual = status_residual(
        pokemon, battle
    )

    residual += weather_residual(pokemon, battle) + terrain_residual(pokemon, battle)

    net_damage = max(
        0.0,
        damage - recovery + residual
    )

    return net_damage / hp


def switch_advantage(current, replacement,
                     opponents, battle=None):

    current_danger = danger_level(
        current, opponents, battle
    )

    replacement_danger = danger_level(
        replacement, opponents, battle
    )

    return current_danger - replacement_danger


def setup_safety(pokemon, opponents, battle=None):

    danger = danger_level(
        pokemon, opponents, battle
    )

    return max(0.0, min(1.0, 1.0 - danger))


def contextual_effects(move, pokemon, opponents,
                       status_score, boost_score,
                       battle=None):

    if move.category.name != "STATUS":
        return status_score, boost_score

    danger = danger_level(
        pokemon, opponents, battle
    )

    safety = setup_safety(
        pokemon, opponents, battle
    )

    if status_score > 0:

        status_score *= 0.5 + safety * 1.5

    if boost_score > 0:

        boost_score *= 0.2 + safety * 2.8

    if danger >= 1.0:

        boost_score *= 0.25

    return status_score, boost_score
