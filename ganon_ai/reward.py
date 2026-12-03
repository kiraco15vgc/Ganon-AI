def pokemon_loss(pokemon):

    if pokemon.fainted:
        return 1.5

    if not pokemon.max_hp:
        return 0.0

    return 1 - pokemon.current_hp_fraction


def battle_value(battle):

    own_loss = sum(
        pokemon_loss(pokemon)
        for pokemon in battle.team.values()
    )

    opponent_loss = sum(
        pokemon_loss(pokemon)
        for pokemon in battle.opponent_team.values()
    )

    return opponent_loss - own_loss