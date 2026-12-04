from ganon_ai.mechanics import status_blocked
from poke_env.battle import Target
from ganon_ai.items import status_berry_modifier
from ganon_ai.mechanics import active_allies
from ganon_ai.items import effective_accuracy
from ganon_ai.items import secondary_effect_blocked
from ganon_ai.items import stat_drop_item_modifier
from ganon_ai.items import mental_herb_modifier
from ganon_ai.items import MENTAL_HERB_MOVES

def status_value(status, target):

    if target.fainted or target.status is not None:
        return 0.0

    types = {
        t.name for t in target.types
        if t is not None
    }

    if status == "brn":

        if "FIRE" in types:
            return 0.0

        if target.base_stats["atk"] > target.base_stats["spa"]:
            return 1.5

        return 0.5

    if status == "par":
        return 0.0 if "ELECTRIC" in types else 1.2

    if status in ("psn", "tox"):

        if "POISON" in types or "STEEL" in types:
            return 0.0

        return 0.8

    if status == "slp":
        return 1.8

    if status == "frz":
        return 0.0 if "ICE" in types else 1.5

    return 0.0



def evaluate_status(move, target,
                    attacker=None, battle=None):

    if target.fainted:
        return 0.0

    if move.base_power > 0 or move.id == "thunderwave":

        if target.damage_multiplier(move) == 0:
            return 0.0

    opponents = []

    if attacker is not None:

        opponents = [attacker] + active_allies(
            attacker, battle
        )

    
    score = 0.0

    if move.id in MENTAL_HERB_MOVES:

        score += 0.6 * mental_herb_modifier(
            target, move, battle
        )

    if move.status:

        if not status_blocked(
            attacker,
            target,
            move.status,
            battle,
            move.id
        ):

            score += (
                status_value(move.status, target)
                * status_berry_modifier(
                    target,
                    move.status,
                    battle,
                    opponents
                )
            )
    if secondary_effect_blocked(attacker, target, move, battle):
        return score * effective_accuracy(attacker, target, move, battle)
    for secondary in move.secondary or []:

        status = secondary.get("status")

        if status is None:
            continue

        if status_blocked(
            attacker,
            target,
            status,
            battle,
            move.id
        ):
            continue

        chance = secondary.get("chance", 100) / 100

        score += (
            status_value(status, target)
            * chance
            * status_berry_modifier(
                target,
                status,
                battle,
                opponents
            )
        )

    return score * effective_accuracy(
        attacker, target, move, battle
    )


def boost_value(boosts, pokemon):

    score = 0.0

    for stat, change in (boosts or {}).items():

        current = pokemon.boosts.get(stat, 0)
        new = max(-6, min(6, current + change))

        score += new - current

    return score



def evaluate_boosts(move, pokemon, targets,
                    battle=None):

    score = protected_boost_value(
        pokemon,
        move.self_boost,
        battle
    )

    if getattr(move.target, "name", None) == "SELF":

        score += protected_boost_value(
            pokemon,
            move.boosts,
            battle
        )

    for target in targets:

        if target is None or target.fainted:
            continue

        accuracy = effective_accuracy(
            pokemon, target, move, battle
        )

        if move.base_power > 0:

            if target.damage_multiplier(move) == 0:
                continue

        if getattr(move.target, "name", None) != "SELF":

            score -= protected_boost_value(
                target,
                move.boosts,
                battle,
                from_opponent=True
            ) * accuracy

        for secondary in move.secondary or []:

            chance = secondary.get(
                "chance", 100
            ) / 100

            if not secondary_effect_blocked(
                pokemon, target, move, battle
            ):

                score -= protected_boost_value(
                    target,
                    secondary.get("boosts"),
                    battle,
                    from_opponent=True
                ) * chance * accuracy

    for secondary in move.secondary or []:

        chance = secondary.get(
            "chance", 100
        ) / 100

        self_boosts = secondary.get(
            "self", {}
        ).get("boosts")

        score += protected_boost_value(
            pokemon,
            self_boosts,
            battle
        ) * chance * move.accuracy

    return score



def evaluate_priority(move, target):

    if target.fainted:
        return 0.0

    if move.priority <= 0 or move.base_power <= 0:
        return 0.0

    if target.damage_multiplier(move) == 0:
        return 0.0

    return (
        move.priority
        * (1 - target.current_hp_fraction)
        * move.accuracy
    )


def possible_moves(pokemon):

    return sorted(pokemon.learnset)

def protected_boost_value(pokemon, boosts,
                          battle=None,
                          from_opponent=False):

    score = 0.0
    

    for stat, amount in (boosts or {}).items():

        amount = stat_drop_item_modifier(
            pokemon,
            stat,
            amount,
            battle,
            from_opponent
        )

        current = pokemon.boosts.get(stat, 0)

        new_stage = max(
            -6, min(6, current + amount)
        )

        score += new_stage - current

    return score
