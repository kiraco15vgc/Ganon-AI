"""Terrain, groundedness and other field effects for Gen 9."""
from poke_env.battle import Field, Effect, PokemonType, SideCondition
from ganon_ai.mechanics import active_ability

TERRAIN_MOVES = {'electricterrain':Field.ELECTRIC_TERRAIN,'grassyterrain':Field.GRASSY_TERRAIN,
                 'mistyterrain':Field.MISTY_TERRAIN,'psychicterrain':Field.PSYCHIC_TERRAIN}
TERRAIN_ABILITIES = {'electricsurge':Field.ELECTRIC_TERRAIN,'hadronengine':Field.ELECTRIC_TERRAIN,
                    'grassysurge':Field.GRASSY_TERRAIN,'mistysurge':Field.MISTY_TERRAIN,
                    'psychicsurge':Field.PSYCHIC_TERRAIN}
BOOST_TYPES = {Field.ELECTRIC_TERRAIN:PokemonType.ELECTRIC,Field.GRASSY_TERRAIN:PokemonType.GRASS,
               Field.PSYCHIC_TERRAIN:PokemonType.PSYCHIC}


def terrain(battle):
    return next((f for f in getattr(battle,'fields',{}) if getattr(f, "is_terrain", False)),None)


def grounded(pokemon,battle=None,entry=False):
    from ganon_ai.items import active_item
    item=active_item(pokemon,battle)
    effects={} if entry else getattr(pokemon,'effects',{})
    if Field.GRAVITY in getattr(battle,'fields',{}) or item=='ironball' or Effect.SMACK_DOWN in effects or Effect.INGRAIN in effects: return True
    if item=='airballoon' or active_ability(pokemon,battle)=='levitate' or Effect.MAGNET_RISE in effects or any(e.name=='TELEKINESIS' for e in effects): return False
    return PokemonType.FLYING not in pokemon.types


def terrain_move(attacker,move_type,power,move_id,battle):
    t=terrain(battle)
    if not grounded(attacker,battle): return move_type,power
    if move_id=='terrainpulse' and t is not None:
        return BOOST_TYPES.get(t,PokemonType.FAIRY),power*2
    if move_id=='expandingforce' and t==Field.PSYCHIC_TERRAIN: power*=1.5
    return move_type,power


def terrain_damage_modifier(attacker,defender,move_type,move_id,battle):
    t=terrain(battle)
    modifier=1.0
    if t is None: return modifier
    if grounded(attacker,battle) and BOOST_TYPES.get(t)==move_type: modifier*=1.3
    if grounded(defender,battle):
        if t==Field.MISTY_TERRAIN and move_type==PokemonType.DRAGON: modifier*=.5
        if t==Field.GRASSY_TERRAIN and move_id in ('earthquake','bulldoze','magnitude'): modifier*=.5
        if t==Field.ELECTRIC_TERRAIN and move_id=='risingvoltage': modifier*=2
    if t==Field.ELECTRIC_TERRAIN and move_id=='psyblade': modifier*=1.5
    return modifier


def terrain_priority_blocked(defender,battle):
    return terrain(battle)==Field.PSYCHIC_TERRAIN and grounded(defender,battle)


def terrain_status_blocked(defender,status,battle):
    t=terrain(battle)
    if t not in (Field.ELECTRIC_TERRAIN,Field.MISTY_TERRAIN) or not grounded(defender,battle): return False
    name=getattr(status,'name',str(status)).upper()
    return (t==Field.ELECTRIC_TERRAIN and name=='SLP') or (t==Field.MISTY_TERRAIN and name in ('BRN','FRZ','PAR','PSN','TOX','SLP','CONFUSION'))


def terrain_residual(pokemon,battle):
    from ganon_ai.items import healing_blocked
    if terrain(battle)==Field.GRASSY_TERRAIN and grounded(pokemon,battle) and not healing_blocked(pokemon): return -1/16
    return 0.0


def screen_modifier(attacker,defender,physical,battle,move_id=None):
    if battle is None or active_ability(attacker,battle)=='infiltrator': return 1.0
    move=attacker.moves.get(move_id)
    if move is not None and ('ignorescreens' in move.flags or move.id in ('brickbreak','psychicfangs','ragingbull')): return 1.0
    own=any(p is defender for p in getattr(battle,'active_pokemon',[])) or any(p is defender for p in getattr(battle,'team',{}).values())
    conditions=getattr(battle,'side_conditions' if own else 'opponent_side_conditions',{})
    if SideCondition.AURORA_VEIL in conditions or (SideCondition.REFLECT if physical else SideCondition.LIGHT_SCREEN) in conditions: return 2/3
    return 1.0


def terrain_affinity(pokemon,t,battle):
    if pokemon is None or pokemon.fainted: return 0.0
    ability=active_ability(pokemon,battle)
    score=.45 if t==Field.ELECTRIC_TERRAIN and ability in ('surgesurfer','quarkdrive','hadronengine') else 0.0
    if not grounded(pokemon,battle): return score
    if t in BOOST_TYPES and (BOOST_TYPES[t] in pokemon.types or any(m.type==BOOST_TYPES[t] and m.base_power>0 for m in pokemon.moves.values())): score+=.3
    if t==Field.GRASSY_TERRAIN: score+=.15
    if t in (Field.MISTY_TERRAIN,Field.ELECTRIC_TERRAIN): score+=.12
    if t==Field.PSYCHIC_TERRAIN:
        score+=.15
        score-=.35*any(m.priority>0 and m.base_power>0 for m in pokemon.moves.values())
    return score


def terrain_set_value(battle,setter,desired,outgoing=None):
    from ganon_ai.items import active_item
    old=terrain(battle)
    if old==desired: return 0.0
    own=[p for p in battle.active_pokemon if p is not outgoing and p is not setter]+[setter]
    rivals=battle.opponent_active_pokemon
    def advantage(t): return sum(terrain_affinity(p,t,battle) for p in own)-sum(terrain_affinity(p,t,battle) for p in rivals)
    return max(-1.5,min(1.5,(advantage(desired)-advantage(old))*(1.25 if active_item(setter,battle)=='terrainextender' else 1)))


def field_move_value(battle,pokemon,move):
    from ganon_ai.weather import WEATHER_MOVES,weather_set_value,current_weather,weather_healing,SNOW
    from ganon_ai.items import healing_blocked
    mid=move.id
    if mid in WEATHER_MOVES: return weather_set_value(battle,pokemon,WEATHER_MOVES[mid]),0.0
    if mid in TERRAIN_MOVES: return terrain_set_value(battle,pokemon,TERRAIN_MOVES[mid]),0.0
    sides={'reflect':SideCondition.REFLECT,'lightscreen':SideCondition.LIGHT_SCREEN,'auroraveil':SideCondition.AURORA_VEIL,'safeguard':SideCondition.SAFEGUARD}
    if mid in sides:
        if sides[mid] in battle.side_conditions or (mid=='auroraveil' and current_weather(battle) not in SNOW): return -0.5,0.0
        return .7 if mid=='auroraveil' else .45,0.0
    heal=weather_healing(pokemon,mid,battle)
    if heal is None and mid in ('recover','roost','slackoff','softboiled','milkdrink','healorder'): heal=.5
    if heal is not None:
        return (0.0 if healing_blocked(pokemon) else min(heal,1-pokemon.current_hp_fraction)*2),0.0
    if mid in ('tailwind','trickroom'):
        from ganon_ai.speed import effective_speed
        own=[effective_speed(p,battle) for p in battle.active_pokemon if p and not p.fainted]
        rival=[effective_speed(p,battle,opponent=True) for p in battle.opponent_active_pokemon if p and not p.fainted]
        if not own or not rival:return 0.0,0.0
        if mid=='tailwind':
            if SideCondition.TAILWIND in battle.side_conditions or Field.TRICK_ROOM in battle.fields: return 0.0,-.5
            return 0.0, sum(a<=b<a*2 for a in own for b in rival)/(len(own)*len(rival))
        slow=sum(a<b for a in own for b in rival)/(len(own)*len(rival))
        value=2*slow-1
        return 0.0,-value if Field.TRICK_ROOM in battle.fields else value
    return 0.0,0.0


def switch_field_value(battle,current,replacement):
    from ganon_ai.weather import WEATHER_ABILITIES,weather_set_value
    ability=active_ability(replacement,battle)
    if ability in WEATHER_ABILITIES: return weather_set_value(battle,replacement,WEATHER_ABILITIES[ability],current)
    if ability in TERRAIN_ABILITIES: return terrain_set_value(battle,replacement,TERRAIN_ABILITIES[ability],current)
    return 0.0
