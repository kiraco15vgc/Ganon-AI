"""Generation 9 weather helpers for the approximate tactical model."""
from poke_env.battle import Weather, PokemonType
from ganon_ai.mechanics import active_ability, weather_is_active

SUN = (Weather.SUNNYDAY, Weather.DESOLATELAND)
RAIN = (Weather.RAINDANCE, Weather.PRIMORDIALSEA)
SNOW = (Weather.SNOW, Weather.HAIL)
WEATHER_MOVES = {'sunnyday': Weather.SUNNYDAY, 'raindance': Weather.RAINDANCE,
                 'sandstorm': Weather.SANDSTORM, 'snowscape': Weather.SNOW}
WEATHER_ABILITIES = {'drought': Weather.SUNNYDAY, 'orichalcumpulse': Weather.SUNNYDAY,
                     'drizzle': Weather.RAINDANCE, 'sandstream': Weather.SANDSTORM,
                     'snowwarning': Weather.SNOW}
ROCKS = {Weather.SUNNYDAY:'heatrock', Weather.RAINDANCE:'damprock',
         Weather.SANDSTORM:'smoothrock', Weather.SNOW:'icyrock'}


def current_weather(battle):
    if battle is None or not weather_is_active(battle):
        return None
    return next(iter(getattr(battle, 'weather', {})), None)


def personal_weather(pokemon, battle):
    from ganon_ai.items import active_item
    weather = current_weather(battle)
    if weather in SUN + RAIN and active_item(pokemon, battle) == 'utilityumbrella':
        return None
    return weather


def weather_damage_modifier(move_type, battle=None, attacker=None, defender=None, move_id=None):
    weather = personal_weather(defender, battle) if defender is not None else current_weather(battle)
    if weather == Weather.DESOLATELAND and move_type == PokemonType.WATER:
        return 0.0
    if weather == Weather.PRIMORDIALSEA and move_type == PokemonType.FIRE:
        return 0.0
    if weather in SUN:
        if move_type == PokemonType.FIRE or move_id == 'hydrosteam': return 1.5
        if move_type == PokemonType.WATER: return 0.5
    if weather in RAIN:
        if move_type == PokemonType.WATER: return 1.5
        if move_type == PokemonType.FIRE: return 0.5
    return 1.0


def weather_defense_modifier(pokemon, physical, battle=None):
    weather = current_weather(battle)
    if weather == Weather.SANDSTORM and not physical and PokemonType.ROCK in pokemon.types: return 1.5
    if weather == Weather.SNOW and physical and PokemonType.ICE in pokemon.types: return 1.5
    return 1.0


def weather_attack_modifier(pokemon, physical, battle):
    if personal_weather(pokemon, battle) in SUN:
        ability = active_ability(pokemon, battle)
        if not physical and ability == 'solarpower': return 1.5
        if physical and ability == 'orichalcumpulse': return 4/3
    return 1.0


def weather_move(pokemon, move_type, power, move_id, battle):
    weather = personal_weather(pokemon, battle)
    if move_id == 'weatherball':
        for conditions, kind in ((SUN, PokemonType.FIRE), (RAIN, PokemonType.WATER),
                                 (SNOW, PokemonType.ICE), ((Weather.SANDSTORM,), PokemonType.ROCK)):
            if weather in conditions: return kind, power * 2
    if move_id in ('solarbeam', 'solarblade') and weather in RAIN + SNOW + (Weather.SANDSTORM,):
        power *= 0.5
    return move_type, power


def weather_accuracy(attacker, defender, move, battle):
    """Return (base accuracy override, bypass accuracy check)."""
    weather = personal_weather(attacker, battle)
    if move.id in ('thunder','hurricane'):
        if weather in RAIN: return 1.0, True
        if weather in SUN: return 0.5, False
    if move.id in ('bleakwindstorm','wildboltstorm','sandsearstorm') and weather in RAIN:
        return 1.0, True
    if move.id == 'blizzard' and weather in SNOW: return 1.0, True
    return None, False


def weather_residual(pokemon, battle):
    """Positive = damage; negative = recovery, fractions of max HP."""
    from ganon_ai.items import active_item, healing_blocked
    weather = personal_weather(pokemon, battle)
    ability = active_ability(pokemon, battle)
    if weather == Weather.SANDSTORM:
        if not set(pokemon.types) & {PokemonType.ROCK, PokemonType.GROUND, PokemonType.STEEL} and ability not in ('magicguard','overcoat','sandrush','sandforce','sandveil') and active_item(pokemon,battle) != 'safetygoggles':
            return 1/16
    if weather in SUN and ability in ('dryskin','solarpower'): return 1/8
    if healing_blocked(pokemon): return 0.0
    if weather in RAIN and ability == 'dryskin': return -1/8
    if weather in RAIN and ability == 'raindish': return -1/16
    if weather in SNOW and ability == 'icebody': return -1/16
    return 0.0


def weather_healing(pokemon, move_id, battle):
    weather = personal_weather(pokemon, battle)
    if move_id in ('synthesis','moonlight','morningsun'):
        return 2/3 if weather in SUN else 0.5 if weather is None else 0.25
    if move_id == 'shoreup': return 2/3 if weather == Weather.SANDSTORM else 0.5
    return None


def weather_affinity(pokemon, weather, battle):
    if pokemon is None or pokemon.fainted: return 0.0
    from ganon_ai.items import active_item
    ability = active_ability(pokemon, battle)
    types = set(pokemon.types)
    moves = list(pokemon.moves.values())
    damaging = {m.type for m in moves if m.base_power > 0}
    score = 0.0
    if weather in SUN:
        score += .35 * (PokemonType.FIRE in damaging or PokemonType.FIRE in types)
        score -= .25 * (PokemonType.WATER in damaging or PokemonType.WATER in types)
        score += .45 * (ability in ('chlorophyll','solarpower','flowergift','protosynthesis','orichalcumpulse'))
        score -= .3 * (ability == 'dryskin')
    elif weather in RAIN:
        score += .35 * (PokemonType.WATER in damaging or PokemonType.WATER in types)
        score -= .25 * (PokemonType.FIRE in damaging or PokemonType.FIRE in types)
        score += .45 * (ability in ('swiftswim','raindish','dryskin','hydration'))
        score += .2 * any(m.id in ('thunder','hurricane') for m in moves)
    elif weather == Weather.SANDSTORM:
        score += .25 * (PokemonType.ROCK in types)
        score += .45 * (ability in ('sandrush','sandforce','sandveil'))
        if not types & {PokemonType.ROCK,PokemonType.GROUND,PokemonType.STEEL} and ability not in ('magicguard','overcoat','sandrush','sandforce','sandveil') and active_item(pokemon,battle) != 'safetygoggles': score -= .15
    elif weather in SNOW:
        score += .25 * (PokemonType.ICE in types)
        score += .45 * (ability in ('slushrush','icebody','snowcloak'))
        score += .25 * any(m.id in ('blizzard','auroraveil') for m in moves)
    return score


def weather_set_value(battle, setter, desired, outgoing=None):
    from ganon_ai.items import active_item
    old = current_weather(battle)
    if old in (Weather.PRIMORDIALSEA,Weather.DESOLATELAND,Weather.DELTASTREAM): return 0.0
    if old == desired or not weather_is_active(battle): return 0.0
    own = [p for p in battle.active_pokemon if p is not outgoing and p is not setter] + [setter]
    rivals = battle.opponent_active_pokemon
    def advantage(w):
        return sum(weather_affinity(p,w,battle) for p in own) - sum(weather_affinity(p,w,battle) for p in rivals)
    duration = 1.25 if active_item(setter,battle) == ROCKS.get(desired) else 1.0
    return max(-1.5,min(1.5,(advantage(desired)-advantage(old))*duration))
