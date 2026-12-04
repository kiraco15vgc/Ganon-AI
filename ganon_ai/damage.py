
from poke_env.calc.damage_calc_gen9 import calculate_damage
from ganon_ai.items import effective_accuracy, powder_blocked
from ganon_ai.mechanics import weather_is_active, priority_blocked


def estimate_stats(pokemon):

    stats = pokemon.stats.copy()

    for stat, base in pokemon.base_stats.items():

        if stats.get(stat) is not None:
            continue

        level = pokemon.level

        if stat == "hp":

            stats[stat] = (
                (2 * base + 31) * level // 100
                + level + 10
            )

            if pokemon.species == "shedinja":
                stats[stat] = 1

        else:

            stats[stat] = (
                (2 * base + 31) * level // 100 + 5
            )

    return stats


def damage_range(battle, attacker, defender, move):

    if move.category.name == "STATUS":
        return 0.0, 0.0

    if priority_blocked(attacker, defender, move, battle) or powder_blocked(attacker, defender, move, battle):
        return 0.0, 0.0

    attacker_id = next(
        key for key, pokemon in battle.team.items()
        if pokemon is attacker
    )

    defender_id = next(
        key for key, pokemon in battle.opponent_team.items()
        if pokemon is defender
    )

    original_attacker = attacker.stats
    original_defender = defender.stats
    original_weather = battle.weather.copy()

    try:

        attacker.stats = estimate_stats(attacker)
        defender.stats = estimate_stats(defender)

        if original_weather and not weather_is_active(battle):
            battle.weather.clear()

        minimum, maximum = calculate_damage(
            attacker_id,
            defender_id,
            move,
            battle
        )

        hp = defender.stats["hp"]

        return minimum / hp, maximum / hp

    finally:

        attacker.stats = original_attacker
        defender.stats = original_defender
        if battle.weather != original_weather:
            battle.weather.clear()
            battle.weather.update(original_weather)


def evaluate_damage(battle, attacker, defender, move):

    minimum, maximum = damage_range(
        battle, attacker, defender, move
    )

    average = (minimum + maximum) / 2

    return min(
        average,
        defender.current_hp_fraction
    ) * effective_accuracy(attacker, defender, move, battle)
