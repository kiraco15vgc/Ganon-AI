
def stat_multiplier(stage):

    if stage >= 0:
        return (2 + stage) / 2

    return 2 / (2 - stage)


def estimate_stat(pokemon, stat):

    base = pokemon.base_stats[stat]
    level = pokemon.level

    if stat == "hp":
        return (2 * base + 31) * level // 100 + level + 10

    value = (2 * base + 31) * level // 100 + 5

    return value * stat_multiplier(
        pokemon.boosts.get(stat, 0)
    )


def estimated_hit(attacker, defender, move_type,
                  power, physical):

    attack = estimate_stat(
        attacker, "atk" if physical else "spa"
    )

    defense = estimate_stat(
        defender, "def" if physical else "spd"
    )

    stab = 1.5 if move_type in attacker.types else 1.0

    effectiveness = defender.damage_multiplier(move_type)

    damage = (
        (2 * attacker.level / 5 + 2)
        * power * attack / max(defense, 1)
        / 50 + 2
    )

    damage *= stab * effectiveness * 0.925

    return damage / max(estimate_stat(defender, "hp"), 1)


def incoming_damage(pokemon, opponents):

    total = 0.0

    for rival in opponents:

        if rival is None or rival.fainted:
            continue

        possible = []

        for move in rival.moves.values():

            if move.base_power <= 0:
                continue

            possible.append(
                estimated_hit(
                    rival,
                    pokemon,
                    move.type,
                    move.base_power,
                    move.category.name == "PHYSICAL"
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
                            move_type, 80, physical
                        )
                    )

        total += max(possible, default=0.0)

    return total


def danger_level(pokemon, opponents):

    damage = incoming_damage(pokemon, opponents)

    hp = max(pokemon.current_hp_fraction, 0.01)

    return damage / hp


def switch_advantage(current, replacement, opponents):

    current_danger = danger_level(
        current, opponents
    )

    replacement_danger = danger_level(
        replacement, opponents
    )

    return current_danger - replacement_danger


def setup_safety(pokemon, opponents):

    danger = danger_level(pokemon, opponents)

    return max(0.0, min(1.0, 1.0 - danger))
def contextual_effects(move, pokemon, opponents,
                       status_score, boost_score):

    if move.category.name != "STATUS":
        return status_score, boost_score

    danger = danger_level(pokemon, opponents)
    safety = setup_safety(pokemon, opponents)

    if status_score > 0:

        status_score *= 0.5 + safety * 1.5

    if boost_score > 0:

        boost_score *= 0.2 + safety * 2.8

    if danger >= 1.0:

        boost_score *= 0.25

    return status_score, boost_score