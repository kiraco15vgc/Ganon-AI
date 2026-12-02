
from poke_env.battle import Target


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


def evaluate_status(move, target):

    if target.fainted:
        return 0.0

    if move.base_power > 0 or move.id == "thunderwave":

        if target.damage_multiplier(move) == 0:
            return 0.0

    score = 0.0

    if move.status is not None:

        score += status_value(
            move.status.name.lower(), target
        )

    for effect in move.secondary:

        if "status" in effect:

            chance = effect.get("chance", 100) / 100

            score += chance * status_value(
                effect["status"], target
            )

    return score * move.accuracy


def boost_value(boosts, pokemon):

    score = 0.0

    for stat, change in (boosts or {}).items():

        current = pokemon.boosts.get(stat, 0)
        new = max(-6, min(6, current + change))

        score += new - current

    return score


def evaluate_boosts(move, pokemon, targets):

    score = boost_value(move.self_boost, pokemon)

    if move.target == Target.SELF:

        score += boost_value(move.boosts, pokemon)

    else:

        for target in targets:

            if target and not target.fainted:

                if move.base_power > 0:
                    if target.damage_multiplier(move) == 0:
                        continue

                score -= boost_value(move.boosts, target)

                for effect in (move.secondary or []):

                    chance = effect.get("chance", 100) / 100

                    score -= chance * boost_value(
                        effect.get("boosts"), target
                    )

    for effect in move.secondary:

        chance = effect.get("chance", 100) / 100

        score += chance * boost_value(
            effect.get("self", {}).get("boosts"),
            pokemon
        )

    return score * move.accuracy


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
