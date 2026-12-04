
from poke_env.battle import Field, SideCondition, Status
from ganon_ai.mechanics import ability_speed_modifier, active_ability
from ganon_ai.items import active_item


def speed_multiplier(stage):

    if stage >= 0:
        return (2 + stage) / 2

    return 2 / (2 - stage)


def effective_speed(pokemon, battle, opponent=False):

    speed = (pokemon.stats or {}).get("spe")

    if speed is None:

        base = pokemon.base_stats["spe"]
        level = pokemon.level

        speed = (2 * base + 31) * level // 100 + 5

    speed *= speed_multiplier(
        pokemon.boosts.get("spe", 0)
    )

    if active_item(pokemon, battle) == "choicescarf":
        speed *= 1.5

    if active_ability(pokemon, battle) == "quickfeet":

        if pokemon.status is not None:
            speed *= 1.5

    elif pokemon.status == Status.PAR:

        speed *= 0.5

    if opponent:
        conditions = battle.opponent_side_conditions
    else:
        conditions = battle.side_conditions

    if SideCondition.TAILWIND in conditions:
        speed *= 2

    speed *= ability_speed_modifier(pokemon, battle)

    return max(1, int(speed))


def acts_first(battle, pokemon, rival,
               move_priority=0, rival_priority=0):

    if move_priority > rival_priority:
        return 1.0

    if move_priority < rival_priority:
        return 0.0

    opponent_side = getattr(battle, "opponent_active_pokemon", [])
    own_side = getattr(battle, "active_pokemon", [])
    reversed_sides = any(p is pokemon for p in opponent_side) or any(p is rival for p in own_side)
    own_speed = effective_speed(pokemon, battle, opponent=reversed_sides)
    rival_speed = effective_speed(rival, battle, opponent=not reversed_sides)

    if own_speed == rival_speed:
        return 0.5

    if Field.TRICK_ROOM in battle.fields:

        return 1.0 if own_speed < rival_speed else 0.0

    return 1.0 if own_speed > rival_speed else 0.0
