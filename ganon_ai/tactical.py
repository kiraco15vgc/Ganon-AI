
from ganon_ai.damage import damage_range
from ganon_ai.speed import acts_first


def knockout_probability(minimum, maximum, hp):

    if minimum >= hp:
        return 1.0

    if maximum < hp:
        return 0.0

    if maximum == minimum:
        return 0.0

    return (maximum - hp) / (maximum - minimum)


def rival_priority(rival):

    priorities = [
        move.priority
        for move in rival.moves.values()
        if move.base_power > 0
    ]

    return max(priorities, default=0)


def knockout_before_attack(battle, pokemon, rival, move):

    if rival.fainted or move.base_power <= 0:
        return 0.0

    minimum, maximum = damage_range(
        battle, pokemon, rival, move
    )

    knockout = knockout_probability(
        minimum,
        maximum,
        rival.current_hp_fraction
    )

    first = acts_first(
        battle,
        pokemon,
        rival,
        move.priority,
        rival_priority(rival)
    )

    return knockout * first * move.accuracy
