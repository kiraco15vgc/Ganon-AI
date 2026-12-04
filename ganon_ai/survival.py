
from itertools import product

from poke_env.battle import Target, Move

from ganon_ai.strategy import estimated_hit
from ganon_ai.speed import acts_first
from ganon_ai.mechanics import (
    effective_priority,
    priority_blocked
)
from ganon_ai.items import effective_accuracy
from ganon_ai.tactical import knockout_before_attack


SPREAD_TARGETS = (
    Target.ALL,
    Target.ALL_ADJACENT,
    Target.ALL_ADJACENT_FOES
)

ALLY_TARGETS = (
    Target.SELF,
    Target.ADJACENT_ALLY,
    Target.ADJACENT_ALLY_OR_SELF,
    Target.ALLIES,
    Target.ALLY_SIDE,
    Target.ALLY_TEAM
)


def target_probability(battle, move):

    allies = [
        pokemon
        for pokemon in battle.active_pokemon
        if pokemon is not None and not pokemon.fainted
    ]

    if move is not None:

        if move.target in ALLY_TARGETS:
            return 0.0

        if move.target in SPREAD_TARGETS:
            return 1.0

    return 1.0 / max(len(allies), 1)


def rival_threat(battle, rival, pokemon, priority):

    threats = []
    known_damage = False

    for move in rival.moves.values():

        if move.base_power <= 0:
            continue

        known_damage = True
        if priority_blocked(rival, pokemon, move, battle):
            continue

        rival_priority = effective_priority(
            rival, move, battle
        )

        first = acts_first(
            battle,
            rival,
            pokemon,
            rival_priority,
            priority
        )

        damage = estimated_hit(
            rival,
            pokemon,
            move.type,
            move.base_power,
            move.category.name == "PHYSICAL",
            battle,
            move.id
        )

        if move.target in (
            Target.ALL_ADJACENT,
            Target.ALL_ADJACENT_FOES
        ):
            if target_probability(battle, None) < 1:
                damage *= 0.75

        accuracy = effective_accuracy(
            rival, pokemon, move, battle
        )

        chance = (
            first
            * accuracy
            * target_probability(battle, move)
        )

        threats.append((damage, chance))

    if not threats and not known_damage:

        first = acts_first(
            battle, rival, pokemon, 0, priority
        )

        for move_type in rival.types:

            if move_type is None:
                continue

            for physical in (True, False):

                damage = estimated_hit(
                    rival,
                    pokemon,
                    move_type,
                    80,
                    physical,
                    battle
                )

                chance = (
                    first
                    * target_probability(battle, None)
                )

                threats.append((damage, chance))

    return max(
        threats,
        key=lambda threat: threat[0] * threat[1],
        default=(0.0, 0.0)
    )


def ko_risk_from_threats(hp, threats):

    risk = 0.0

    for scenario in product(
        (False, True), repeat=len(threats)
    ):

        damage = 0.0
        probability = 1.0

        for hit, threat in zip(scenario, threats):

            hit_damage, chance = threat

            chance = min(1.0, max(0.0, chance))

            if hit:
                damage += hit_damage
                probability *= chance

            else:
                probability *= 1.0 - chance

        if damage >= hp:
            risk += probability

    return min(1.0, max(0.0, risk))


def ally_knockout_chance(
    battle, ally, ally_order, rival, rival_slot
):

    if ally is None or ally.fainted:
        return 0.0

    if ally_order is None:
        return 0.0

    move = ally_order.order

    if not isinstance(move, Move):
        return 0.0

    if move.base_power <= 0:
        return 0.0

    if ally_order.move_target != rival_slot + 1:
        return 0.0

    chance = knockout_before_attack(
        battle, ally, rival, move
    )

    return min(1.0, max(0.0, chance))


def ko_risk_before_action(
    battle, pokemon, move,
    ally=None, ally_order=None
):

    if pokemon is None or pokemon.fainted:
        return 0.0

    hp = max(pokemon.current_hp_fraction, 0.01)

    priority = effective_priority(
        pokemon, move, battle
    )

    threats = []

    for rival_slot, rival in enumerate(
        battle.opponent_active_pokemon
    ):

        if rival is None or rival.fainted:
            continue

        damage, chance = rival_threat(
            battle, rival, pokemon, priority
        )

        ally_ko = ally_knockout_chance(
            battle,
            ally,
            ally_order,
            rival,
            rival_slot
        )

        chance *= 1.0 - ally_ko

        threats.append((damage, chance))

    return ko_risk_from_threats(hp, threats)




def survival_factor(
    battle, pokemon, move,
    ally=None, ally_order=None
):

    risk = ko_risk_before_action(
        battle, pokemon, move,
        ally, ally_order
    )

    return 1.0 - 0.3 * risk
