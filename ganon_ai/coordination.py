
from poke_env.battle import Move, Target

from ganon_ai.strategy import danger_level
from ganon_ai.tactical import knockout_before_attack
from ganon_ai.damage import damage_range
from ganon_ai.tactical import knockout_probability
from poke_env.battle import Pokemon
from ganon_ai.strategy import estimated_hit
from ganon_ai.speed import acts_first
from ganon_ai.mechanics import telepathy_immunity

PROTECT_MOVES = {
    "protect",
    "detect",
    "spikyshield",
    "banefulbunker",
    "burningbulwark",
    "silktrap"
}


def is_protect(order):

    return (
        isinstance(order.order, Move)
        and order.order.id in PROTECT_MOVES
    )


def protection_success(pokemon):

    counter = pokemon.protect_counter

    return 1 / (3 ** counter)


def attack_targets(battle, order):

    move = order.order

    if not isinstance(move, Move):
        return []

    if move.base_power <= 0:
        return []

    opponents = battle.opponent_active_pokemon

    if order.move_target in (1, 2):

        return [opponents[order.move_target - 1]]

    if move.target in (
        Target.ALL_ADJACENT,
        Target.ALL_ADJACENT_FOES,
        Target.ALL
    ):

        return opponents

    return []


def protection_value(battle, order, ally_order, slot):

    pokemon = battle.active_pokemon[slot]
    ally = battle.active_pokemon[1 - slot]

    if pokemon is None or pokemon.fainted:
        return 0.0

    if not is_protect(order):
        return 0.0

    opponents = battle.opponent_active_pokemon

    danger = min(
        danger_level(pokemon, opponents, battle), 2.0
    )

    success = protection_success(pokemon)

    score = 0.6 * danger - 0.15

    if ally and not ally.fainted:

        targets = attack_targets(
            battle, ally_order
        )

        for rival in targets:

            if rival is None or rival.fainted:
                continue

            threat = min(
                danger_level(pokemon, [rival], battle), 1.0
            )

            knockout = knockout_before_attack(
                battle,
                ally,
                rival,
                ally_order.order
            )

            score += knockout * threat * 0.8

    score *= success

    score -= (1 - success) * 0.5

    return score


def evaluate_coordination(battle, order):

    first = order.first_order
    second = order.second_order

    score = protection_value(
        battle, first, second, 0
    )

    score += protection_value(
        battle, second, first, 1
    )

    if is_protect(first) and is_protect(second):

        score -= 1.0

    return max(-2.0, min(3.0, score))

def focus_fire_value(battle, order):

    first = order.first_order
    second = order.second_order

    if not isinstance(first.order, Move):
        return 0.0

    if not isinstance(second.order, Move):
        return 0.0

    if first.order.base_power <= 0:
        return 0.0

    if second.order.base_power <= 0:
        return 0.0

    if first.move_target not in (1, 2):
        return 0.0

    if first.move_target != second.move_target:
        return 0.0

    pokemon1, pokemon2 = battle.active_pokemon

    if pokemon1 is None or pokemon2 is None:
        return 0.0

    if pokemon1.fainted or pokemon2.fainted:
        return 0.0

    opponents = battle.opponent_active_pokemon

    rival = opponents[first.move_target - 1]

    if rival is None or rival.fainted:
        return 0.0

    hp = rival.current_hp_fraction

    min1, max1 = damage_range(
        battle, pokemon1, rival, first.order
    )

    min2, max2 = damage_range(
        battle, pokemon2, rival, second.order
    )

    accuracy1 = first.order.accuracy
    accuracy2 = second.order.accuracy

    ko1 = knockout_probability(min1, max1, hp)
    ko2 = knockout_probability(min2, max2, hp)

    combined_ko = knockout_probability(
        min1 + min2,
        max1 + max2,
        hp
    )

    total_ko = (
        accuracy1 * accuracy2 * combined_ko
        + accuracy1 * (1 - accuracy2) * ko1
        + accuracy2 * (1 - accuracy1) * ko2
    )

    individual_ko = max(
        ko1 * accuracy1,
        ko2 * accuracy2
    )

    score = 1.5 * (total_ko - individual_ko)

    living_rivals = sum(
        1 for p in opponents
        if p is not None and not p.fainted
    )

    if living_rivals > 1:
        score -= 0.7 * individual_ko

    return score

def ally_damage_adjustment(battle, order):

    orders = [order.first_order, order.second_order]

    adjustment = 0.0

    for slot in range(2):

        attack_order = orders[slot]
        ally_order = orders[1 - slot]

        move = attack_order.order

        if not isinstance(move, Move):
            continue

        if move.base_power <= 0:
            continue

        if move.target not in (
            Target.ALL_ADJACENT,
            Target.ALL
        ):
            continue

        attacker = battle.active_pokemon[slot]
        ally = battle.active_pokemon[1 - slot]

        if attacker is None or attacker.fainted:
            continue

        power = move.base_power / 100

        old_penalty = 0.0

        if ally and not ally.fainted:

            if not telepathy_immunity(
                attacker, ally, move, battle
            ):

                old_penalty = min(
                    5.0,
                    power * ally.damage_multiplier(move)
                )

        if isinstance(ally_order.order, Pokemon):

            ally = ally_order.order

        if ally is None or ally.fainted:

            adjustment -= old_penalty
            continue

        if telepathy_immunity(
            attacker, ally, move, battle
        ):
            new_penalty = 0.0

        else:

            effectiveness = ally.damage_multiplier(move)

            new_penalty = power * effectiveness

        if is_protect(ally_order):

            if ally_order.order.priority > move.priority:

                if not move.breaks_protect:

                    success = protection_success(ally)

                    new_penalty *= 1 - success

        new_penalty = min(5.0, new_penalty)

        adjustment += new_penalty - old_penalty

    return adjustment

def support_value(battle, order):

    orders = [order.first_order, order.second_order]

    damage_bonus = 0.0
    support_bonus = 0.0

    for slot in range(2):

        support_order = orders[slot]
        ally_order = orders[1 - slot]

        pokemon = battle.active_pokemon[slot]
        ally = battle.active_pokemon[1 - slot]

        if pokemon is None or ally is None:
            continue

        if pokemon.fainted or ally.fainted:
            continue

        move = support_order.order
        ally_move = ally_order.order

        if not isinstance(move, Move):
            continue

        if not isinstance(ally_move, Move):
            continue

        if move.id == "helpinghand":

            if ally_move.base_power <= 0:
                continue

            for rival in attack_targets(battle, ally_order):

                if rival is None or rival.fainted:
                    continue

                minimum, maximum = damage_range(
                    battle, ally, rival, ally_move
                )

                average = (minimum + maximum) / 2
                hp = rival.current_hp_fraction

                normal = min(average, hp)
                boosted = min(average * 1.5, hp)

                damage_bonus += (
                    boosted - normal
                ) * ally_move.accuracy

        elif move.id in ("followme", "ragepowder"):

            if is_protect(ally_order):
                continue

            saved_damage = 0.0
            received_damage = 0.0

            for rival in battle.opponent_active_pokemon:

                if rival is None or rival.fainted:
                    continue

                if rival.ability in (
                    "stalwart", "propellertail"
                ):
                    continue

                if move.id == "ragepowder":

                    types = [
                        t.name for t in rival.types
                        if t is not None
                    ]

                    if "GRASS" in types:
                        continue

                    if rival.ability == "overcoat":
                        continue

                    if rival.item == "safetygoggles":
                        continue

                threats = []

                for attack in rival.moves.values():

                    if attack.base_power <= 0:
                        continue

                    if attack.id == "snipeshot":
                        continue

                    if attack.target not in (
                        Target.NORMAL,
                        Target.ADJACENT_FOE,
                        Target.ANY
                    ):
                        continue

                    first = acts_first(
                        battle, pokemon, rival,
                        move.priority, attack.priority
                    )

                    physical = (
                        attack.category.name == "PHYSICAL"
                    )

                    ally_damage = estimated_hit(
                        rival, ally, attack.type,
                        attack.base_power, physical, battle, attack.id
                    )

                    own_damage = estimated_hit(
                        rival, pokemon, attack.type,
                        attack.base_power, physical, battle, attack.id
                    )

                    threats.append((
                        ally_damage * first,
                        own_damage * first
                    ))

                if threats:

                    saved, received = max(
                        threats, key=lambda x: x[0]
                    )

                    saved_damage += saved
                    received_damage += received

            ally_risk = min(
                saved_damage /
                max(ally.current_hp_fraction, 0.01),
                1.0
            )

            own_risk = min(
                received_damage /
                max(pokemon.current_hp_fraction, 0.01),
                1.0
            )

            support_bonus += 0.8 * (
                ally_risk - own_risk
            )

    return damage_bonus, support_bonus


