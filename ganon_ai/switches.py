
from ganon_ai.strategy import (
    estimated_hit,
    incoming_damage,
    danger_level
)
from ganon_ai.items import effective_accuracy
from poke_env.battle import SideCondition, PokemonType, Field
from ganon_ai.mechanics import active_ability
from ganon_ai.items import active_item


def offensive_pressure(pokemon, opponents, battle):

    if pokemon is None or pokemon.fainted:
        return 0.0

    best_damage = 0.0

    for rival in opponents:

        if rival is None or rival.fainted:
            continue

        for move in pokemon.moves.values():

            if move.base_power <= 0:
                continue

            if getattr(move.target, "name", None) not in (
                "NORMAL",
                "ANY",
                "ADJACENT_FOE",
                "ALL_ADJACENT",
                "ALL_ADJACENT_FOES",
                "RANDOM_NORMAL"
            ):
                continue

            damage = estimated_hit(
                pokemon,
                rival,
                move.type,
                move.base_power,
                move.category.name == "PHYSICAL",
                battle,
                move.id
            )

            accuracy = effective_accuracy(
                pokemon, rival, move, battle
            )

            damage = min(
                max(damage, 0.0),
                rival.current_hp_fraction
            )

            damage *= accuracy

            best_damage = max(best_damage, damage)

    return best_damage


def switch_offensive_value(
    current, replacement, opponents, battle
):

    if current is None or current.fainted:
        return 0.0

    if not current.moves or not replacement.moves:
        return 0.0

    current_pressure = offensive_pressure(
        current, opponents, battle
    )

    replacement_pressure = offensive_pressure(
        replacement, opponents, battle
    )

    return 0.75 * (
        replacement_pressure - current_pressure
    )

def grounded_on_entry(pokemon, battle):

    from ganon_ai.fields import grounded
    return grounded(pokemon, battle, entry=True)


def entry_hazard_damage(pokemon, battle):

    ability = active_ability(pokemon, battle)
    item = active_item(pokemon, battle)

    if ability == "magicguard":
        return 0.0

    if item == "heavydutyboots":
        return 0.0

    conditions = battle.side_conditions
    damage = 0.0

    if SideCondition.STEALTH_ROCK in conditions:

        damage += 0.125 * pokemon.damage_multiplier(
            PokemonType.ROCK
        )

    if grounded_on_entry(pokemon, battle):

        layers = conditions.get(
            SideCondition.SPIKES, 0
        )

        spikes_damage = {
            0: 0.0,
            1: 0.125,
            2: 1.0 / 6.0,
            3: 0.25
        }

        damage += spikes_damage.get(
            min(layers, 3), 0.0
        )

    return min(damage, 1.0)


def switch_entry_value(pokemon, battle):

    damage = entry_hazard_damage(pokemon, battle)

    hp = pokemon.current_hp_fraction

    if damage > 0 and damage >= hp:
        return -5.0

    return -2.0 * damage

def switch_preservation_value(
    current, replacement, opponents, battle
):

    if current is None or current.fainted:
        return 0.0

    if replacement is None or replacement.fainted:
        return 0.0

    current_hp = current.current_hp_fraction
    replacement_hp = replacement.current_hp_fraction

    current_damage = incoming_damage(
        current, opponents, battle
    )

    replacement_damage = incoming_damage(
        replacement, opponents, battle
    )

    replacement_damage += entry_hazard_damage(
        replacement, battle
    )

    if current_damage < current_hp:
        return 0.0

    if replacement_damage >= replacement_hp:
        return 0.0

    safety = 1.0 - (
        replacement_damage / max(replacement_hp, 0.01)
    )

    preservation = current_hp * safety

    return 0.75 * preservation

def repeated_switch_value(
    current, replacement, opponents, battle, previous
):

    if previous is None:
        return 0.0

    previous_turn, outgoing, incoming = previous

    if battle.turn != previous_turn + 1:
        return 0.0

    if current is not incoming:
        return 0.0

    if replacement is not outgoing:
        return 0.0

    current_danger = danger_level(
        current, opponents, battle
    )

    replacement_danger = danger_level(
        replacement, opponents, battle
    )

    if current_danger >= 1.0:
        return 0.0

    if current_danger - replacement_danger >= 0.3:
        return 0.0

    return -0.75



