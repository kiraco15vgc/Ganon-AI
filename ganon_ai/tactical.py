
from ganon_ai.damage import damage_range
from ganon_ai.speed import acts_first
from ganon_ai.mechanics import effective_priority
from ganon_ai.mechanics import priority_blocked
from ganon_ai.items import survival_item_modifier
from ganon_ai.items import effective_accuracy


def knockout_probability(minimum, maximum, hp):

    if minimum >= hp:
        return 1.0

    if maximum < hp:
        return 0.0

    if maximum == minimum:
        return 0.0

    return (maximum - hp) / (maximum - minimum)



def rival_priority(pokemon, battle=None):

    priorities = []

    for move in pokemon.moves.values():

        if move.base_power > 0:

            priorities.append(
                effective_priority(
                    pokemon, move, battle
                )
            )

    return max(priorities, default=0)



def knockout_before_attack(battle, attacker,
                           defender, move):

    if defender.fainted or move.base_power <= 0:
        return 0.0

    if priority_blocked(
        attacker, defender, move, battle
    ):
        return 0.0

    minimum, maximum = damage_range(
        battle, attacker, defender, move
    )

    probability = knockout_probability(
        minimum,
        maximum,
        defender.current_hp_fraction
    )
    probability *= survival_item_modifier(
        defender, move, battle
    )

    first = acts_first(
        battle,
        attacker,
        defender,
        effective_priority(attacker, move, battle),
        rival_priority(defender, battle)
    )

    return probability * first * effective_accuracy(
        attacker,
        defender,
        move,
        battle,
        target_acted=False
    )