
from poke_env.battle import Field, Effect


ABILITY_IMMUNITIES = {
    "levitate": "GROUND",
    "eartheater": "GROUND",
    "waterabsorb": "WATER",
    "stormdrain": "WATER",
    "dryskin": "WATER",
    "voltabsorb": "ELECTRIC",
    "lightningrod": "ELECTRIC",
    "motordrive": "ELECTRIC",
    "flashfire": "FIRE",
    "wellbakedbody": "FIRE",
    "sapsipper": "GRASS"
}


IGNORE_ABILITIES = {
    "moldbreaker",
    "teravolt",
    "turboblaze"
}


IGNORE_ABILITY_MOVES = {
    "sunsteelstrike",
    "moong eistbeam".replace(" ", ""),
    "photongeyser"
}


def ability_immunity(attacker, defender, move_type,
                     battle=None, move_id=None):

    ability = defender.ability

    if ability not in ABILITY_IMMUNITIES:
        return False

    if ABILITY_IMMUNITIES[ability] != move_type.name:
        return False

    effects = getattr(defender, "effects", {})

    if Effect.GASTRO_ACID in effects:
        return False

    if defender.item != "abilityshield":

        if attacker.ability in IGNORE_ABILITIES:
            return False

        if move_id in IGNORE_ABILITY_MOVES:
            return False

        if battle is not None:

            for pokemon in battle.all_active_pokemons:

                if pokemon and not pokemon.fainted:

                    if pokemon.ability == "neutralizinggas":
                        return False

    if ability == "levitate":

        if defender.item == "ironball":
            return False

        if move_id == "thousandarrows":
            return False

        if Effect.SMACK_DOWN in effects:
            return False

        if Effect.INGRAIN in effects:
            return False

        if battle is not None:

            if Field.GRAVITY in battle.fields:
                return False

    return True


def defensive_multiplier(attacker, defender, move_type,
                         battle=None, move_id=None):

    if ability_immunity(
        attacker, defender, move_type,
        battle, move_id
    ):

        return 0.0

    multiplier = defender.damage_multiplier(move_type)
    if move_type == PokemonType.GROUND and hasattr(defender, "types"):
        from ganon_ai.fields import grounded
        from ganon_ai.items import active_item
        if not grounded(defender, battle) and (active_item(defender, battle) == "airballoon" or Effect.MAGNET_RISE in getattr(defender, "effects", {})) and move_id != "thousandarrows":
            return 0.0
        if multiplier == 0 and PokemonType.FLYING in defender.types and (grounded(defender, battle) or move_id == "thousandarrows"):
            other_types = [t for t in defender.types if t is not None and t != PokemonType.FLYING]
            from poke_env.data import GenData
            return move_type.damage_multiplier(*other_types, type_chart=GenData.from_gen(getattr(defender, "gen", 9)).type_chart) if other_types else 1.0
    return multiplier


def active_ability(pokemon, battle=None):

    if pokemon is None:
        return None

    ability = getattr(pokemon, "ability", None)
    effects = getattr(pokemon, "effects", {})
    item = getattr(pokemon, "item", None)

    if Effect.GASTRO_ACID in effects:
        return None

    if item == "abilityshield":
        return ability

    if battle is not None:

        for other in getattr(
            battle, "all_active_pokemons", []
        ):

            if other is None or other is pokemon:
                continue

            if not getattr(other, "fainted", False):

                if getattr(other, "ability", None) == "neutralizinggas":
                    return None

    return ability



def offensive_modifier(attacker, physical, battle=None):

    ability = active_ability(attacker, battle)

    modifier = 1.0

    if physical:

        if ability in ("hugepower", "purepower"):
            modifier *= 2.0

        if ability == "guts" and attacker.status:
            modifier *= 1.5

    return modifier


def defensive_modifier(attacker, defender, move_type,
                       physical, battle=None, move_id=None):

    ability = active_ability(defender, battle)

    attacker_ability = active_ability(attacker, battle)

    if defender.item != "abilityshield":

        if (
            attacker_ability in IGNORE_ABILITIES
            or move_id in IGNORE_ABILITY_MOVES
        ):

            if ability not in ("shadowshield", "prismarmor"):
                ability = None

    modifier = 1.0

    if physical:

        if ability == "furcoat":
            modifier *= 0.5

        if ability == "marvelscale" and defender.status:
            modifier /= 1.5

    else:

        if ability == "icescales":
            modifier *= 0.5

    if ability == "thickfat":

        if move_type.name in ("FIRE", "ICE"):
            modifier *= 0.5

    if ability in ("multiscale", "shadowshield"):

        if defender.current_hp_fraction >= 1.0:
            modifier *= 0.5

    if ability in ("filter", "solidrock", "prismarmor"):

        if defender.damage_multiplier(move_type) > 1:
            modifier *= 0.75

    return modifier

MOVE_FLAG_ABILITIES = {
    "toughclaws": ("contact", 1.3),
    "ironfist": ("punch", 1.2),
    "strongjaw": ("bite", 1.5),
    "megalauncher": ("pulse", 1.5),
    "sharpness": ("slicing", 1.5)
}


LOW_HP_ABILITIES = {
    "torrent": "WATER",
    "blaze": "FIRE",
    "overgrow": "GRASS",
    "swarm": "BUG"
}


TYPE_POWER_ABILITIES = {
    "steelyspirit": ("STEEL", 1.5),
    "rockypayload": ("ROCK", 1.5),
    "transistor": ("ELECTRIC", 1.3),
    "dragonsmaw": ("DRAGON", 1.5)
}


def move_power_modifier(attacker, defender, move_type,
                        power, battle=None, move_id=None):

    ability = active_ability(attacker, battle)

    if power <= 0 or ability is None:
        return 1.0

    move = attacker.moves.get(move_id)

    modifier = 1.0

    if ability in MOVE_FLAG_ABILITIES and move:

        flag, bonus = MOVE_FLAG_ABILITIES[ability]

        if flag in move.flags:
            modifier *= bonus

    if ability == "technician":

        if power <= 60:
            modifier *= 1.5

    if ability == "sheerforce" and move:

        for secondary in move.secondary or []:

            if any(
                key in secondary
                for key in (
                    "status", "volatileStatus",
                    "boosts", "self"
                )
            ):

                modifier *= 1.3
                break

    if ability == "tintedlens":

        effectiveness = defender.damage_multiplier(
            move_type
        )

        if 0 < effectiveness < 1:
            modifier *= 2.0

    if ability in LOW_HP_ABILITIES:

        if attacker.current_hp_fraction <= 1 / 3:

            if move_type.name == LOW_HP_ABILITIES[ability]:
                modifier *= 1.5

    if ability in TYPE_POWER_ABILITIES:

        required_type, bonus = TYPE_POWER_ABILITIES[ability]

        if move_type.name == required_type:
            modifier *= bonus

    return modifier

from poke_env.battle import PokemonType


TYPE_CHANGING_ABILITIES = {
    "pixilate": PokemonType.FAIRY,
    "aerilate": PokemonType.FLYING,
    "refrigerate": PokemonType.ICE,
    "galvanize": PokemonType.ELECTRIC
}


TYPE_CHANGE_EXCEPTIONS = {
    "judgment",
    "multiattack",
    "revelationdance",
    "technoblast",
    "terrainpulse",
    "weatherball",
    "naturalgift",
    "struggle"
}


def effective_move_type(attacker, move_type,
                        battle=None, move_id=None):

    ability = active_ability(attacker, battle)

    move = attacker.moves.get(move_id)

    if move_id in TYPE_CHANGE_EXCEPTIONS:
        return move_type, 1.0

    if move_id == "terablast":

        if attacker.is_terastallized and attacker.tera_type:
            return attacker.tera_type, 1.0

    if ability in TYPE_CHANGING_ABILITIES:

        if move_type == PokemonType.NORMAL:

            return TYPE_CHANGING_ABILITIES[ability], 1.2

    if ability == "normalize":
        return PokemonType.NORMAL, 1.2

    if ability == "liquidvoice" and move:

        if "sound" in move.flags:
            return PokemonType.WATER, 1.0

    return move_type, 1.0


def stab_modifier(attacker, move_type, battle=None):

    adaptability = (
        active_ability(attacker, battle) == "adaptability"
    )

    if attacker.is_terastallized:

        original = move_type in attacker.base_types

        if move_type == attacker.tera_type:

            if original:
                return 2.25 if adaptability else 2.0

            return 2.0 if adaptability else 1.5

        return 1.5 if original else 1.0

    if move_type in attacker.types:
        return 2.0 if adaptability else 1.5

    return 1.0


def critical_probability(attacker, defender,
                         battle=None, move_id=None):

    ability = active_ability(attacker, battle)

    defender_ability = active_ability(defender, battle)

    ignores_ability = (
        ability in IGNORE_ABILITIES
        or move_id in IGNORE_ABILITY_MOVES
    ) and defender.item != "abilityshield"

    if defender_ability in ("battlearmor", "shellarmor"):

        if not ignores_ability:
            return 0.0

    move = attacker.moves.get(move_id)

    ratio = move.crit_ratio if move else 0

    if ratio >= 6:
        return 1.0

    stage = max(0, ratio - 1)

    if ability == "superluck":
        stage += 1

    if any(
        effect.name == "FOCUS_ENERGY"
        for effect in attacker.effects
    ):
        stage += 2

    probabilities = {
        0: 1 / 24,
        1: 1 / 8,
        2: 1 / 2,
        3: 1.0
    }

    return probabilities[min(stage, 3)]


def critical_modifier(attacker, defender,
                      battle=None, move_id=None):

    probability = critical_probability(
        attacker, defender, battle, move_id
    )

    ability = active_ability(attacker, battle)

    critical_damage = 2.25 if ability == "sniper" else 1.5

    return (
        (1 - probability)
        + probability * critical_damage
    )

from poke_env.battle import Weather


WEATHER_SPEED_ABILITIES = {
    "chlorophyll": {
        Weather.SUNNYDAY,
        Weather.DESOLATELAND
    },
    "swiftswim": {
        Weather.RAINDANCE,
        Weather.PRIMORDIALSEA
    },
    "sandrush": {
        Weather.SANDSTORM
    },
    "slushrush": {
        Weather.SNOW,
        Weather.HAIL
    }
}


def weather_is_active(battle):

    if battle is None:
        return False

    for pokemon in getattr(
        battle, "all_active_pokemons", []
    ):

        if pokemon and not pokemon.fainted:

            if active_ability(pokemon, battle) in (
                "cloudnine", "airlock"
            ):
                return False

    return True


def ability_speed_modifier(pokemon, battle=None):

    ability = getattr(pokemon, "ability", None)
    effects = getattr(pokemon, "effects", {})

    if Effect.GASTRO_ACID in effects:
        return 1.0

    if battle is None:
        return 1.0

    if Field.NEUTRALIZING_GAS in getattr(
        battle, "fields", {}
    ):

        if getattr(pokemon, "item", None) != "abilityshield":
            return 1.0

    weather = getattr(battle, "weather", {})
    fields = getattr(battle, "fields", {})

    if ability in WEATHER_SPEED_ABILITIES:

        if weather_is_active(battle):

            for condition in WEATHER_SPEED_ABILITIES[ability]:

                if condition in weather:
                    return 2.0

    if ability == "surgesurfer":

        if Field.ELECTRIC_TERRAIN in fields:
            return 2.0

    if ability == "slowstart":

        if Effect.SLOW_START in effects:
            return 0.5

    if ability == "unburden":

        if any(
            effect.name == "UNBURDEN"
            for effect in effects
        ):
            return 2.0

    return 1.0

PRIORITY_BLOCKING_ABILITIES = {
    "queenlymajesty",
    "armortail",
    "dazzling"
}


def effective_priority(pokemon, move, battle=None):

    priority = move.priority

    ability = active_ability(pokemon, battle)

    if ability == "prankster":

        if move.category.name == "STATUS":
            priority += 1

    elif ability == "galewings":

        if pokemon.current_hp_fraction >= 1.0:

            if move.type == PokemonType.FLYING:
                priority += 1

    elif ability == "triage":

        if "heal" in move.flags:
            priority += 3

    return priority


def priority_blocked(attacker, defender, move,
                     battle=None):

    priority = effective_priority(
        attacker, move, battle
    )

    if priority <= 0:
        return False

    from ganon_ai.fields import terrain_priority_blocked
    if terrain_priority_blocked(defender, battle):
        return True

    ability = active_ability(attacker, battle)

    if ability == "prankster":

        if move.category.name == "STATUS":

            if PokemonType.DARK in defender.types:
                return True

    defenders = [defender]

    if battle is not None:

        for side in (
            getattr(battle, "active_pokemon", []),
            getattr(battle, "opponent_active_pokemon", [])
        ):

            if any(p is defender for p in side):

                defenders = side
                break

    for pokemon in defenders:

        if pokemon is None or pokemon.fainted:
            continue

        defender_ability = active_ability(
            pokemon, battle
        )

        if defender_ability in PRIORITY_BLOCKING_ABILITIES:

            if ability in IGNORE_ABILITIES:

                if pokemon.item != "abilityshield":
                    continue

            return True

    return False

STATUS_IMMUNITIES = {
    "insomnia": {"SLP"},
    "vitalspirit": {"SLP"},
    "immunity": {"PSN", "TOX"},
    "limber": {"PAR"},
    "waterveil": {"BRN"},
    "waterbubble": {"BRN"},
    "thermalexchange": {"BRN"},
    "magmaarmor": {"FRZ"}
}


ALL_STATUS_IMMUNITIES = {
    "purifyingsalt",
    "comatose"
}


def status_blocked(attacker, defender, status,
                   battle=None, move_id=None):

    if status is None:
        return False

    status = getattr(status, "name", str(status)).upper()
    from ganon_ai.fields import terrain_status_blocked
    if terrain_status_blocked(defender, status, battle):
        return True

    ability = active_ability(defender, battle)
    attacker_ability = active_ability(attacker, battle)

    ignores_ability = (
        attacker_ability in IGNORE_ABILITIES
        or move_id in IGNORE_ABILITY_MOVES
    )

    if ability == "comatose":
        return True

    if ignores_ability and defender.item != "abilityshield":
        ability = None

    if ability in ALL_STATUS_IMMUNITIES:
        return True

    if status in STATUS_IMMUNITIES.get(ability, set()):
        return True

    if ability == "leafguard" and battle is not None:

        if weather_is_active(battle):

            if (
                Weather.SUNNYDAY in battle.weather
                or Weather.DESOLATELAND in battle.weather
            ):
                return True

    defenders = [defender]

    if battle is not None:

        for side in (
            getattr(battle, "active_pokemon", []),
            getattr(battle, "opponent_active_pokemon", [])
        ):

            if any(p is defender for p in side):
                defenders = side
                break

    for pokemon in defenders:

        if pokemon is None or pokemon.fainted:
            continue

        ally_ability = active_ability(pokemon, battle)

        if ignores_ability and pokemon.item != "abilityshield":
            continue

        if ally_ability == "sweetveil" and status == "SLP":
            return True

        if ally_ability == "flowerveil":

            if PokemonType.GRASS in defender.types:
                return True

    return False

def active_allies(pokemon, battle):

    if battle is None or pokemon is None:
        return []

    for side in (
        getattr(battle, "active_pokemon", []),
        getattr(battle, "opponent_active_pokemon", [])
    ):

        if any(member is pokemon for member in side):

            return [
                ally for ally in side
                if ally is not None
                and ally is not pokemon
                and not ally.fainted
            ]

    return []


def ally_offensive_modifier(attacker, physical,
                            battle=None, move_type=None):

    modifier = 1.0

    ability = active_ability(attacker, battle)

    allies = active_allies(attacker, battle)

    for ally in allies:

        ally_ability = active_ability(ally, battle)

        if ally_ability == "battery" and not physical:
            modifier *= 1.3

        if ally_ability == "powerspot":
            modifier *= 1.3

        if ally_ability == "steelyspirit" and move_type == PokemonType.STEEL:
            modifier *= 1.5

    if not physical and ability in ("plus", "minus"):

        if any(
            active_ability(ally, battle) in ("plus", "minus")
            for ally in allies
        ):
            modifier *= 1.5

    return modifier


def ally_defensive_modifier(attacker, defender,
                            battle=None, move_id=None):

    modifier = 1.0

    attacker_ability = active_ability(attacker, battle)

    ignores_ability = (
        attacker_ability in IGNORE_ABILITIES
        or move_id in IGNORE_ABILITY_MOVES
    )

    for ally in active_allies(defender, battle):

        if ignores_ability and ally.item != "abilityshield":
            continue

        if active_ability(ally, battle) == "friendguard":
            modifier *= 0.75

    return modifier

def telepathy_immunity(attacker, ally, move,
                       battle=None):

    if ally is None or ally.fainted:
        return False

    if move.base_power <= 0:
        return False

    if active_ability(ally, battle) != "telepathy":
        return False

    if ally.item != "abilityshield":

        if active_ability(attacker, battle) in IGNORE_ABILITIES:
            return False

        if move.id in IGNORE_ABILITY_MOVES:
            return False

    return True

INTIMIDATE_IMMUNITIES = {
    "clearbody",
    "whitesmoke",
    "fullmetalbody",
    "hypercutter",
    "innerfocus",
    "oblivious",
    "owntempo",
    "scrappy"
}


def intimidate_value(pokemon, opponents, battle=None):

    if active_ability(pokemon, battle) != "intimidate":
        return 0.0

    score = 0.0

    for rival in opponents:

        if rival is None or rival.fainted:
            continue

        ability = active_ability(rival, battle)

        if ability in INTIMIDATE_IMMUNITIES:
            continue

        from ganon_ai.items import active_item

        item = active_item(rival, battle)

        if item == "clearamulet":
            continue

        if item == "whiteherb":

            if rival.boosts.get("atk", 0) <= 0:

                if ability not in (
                    "defiant",
                    "competitive",
                    "contrary",
                    "guarddog"
                ):
                    score += 0.05
                    continue

        if any(
            effect.name == "SUBSTITUTE"
            for effect in rival.effects
        ):
            continue

        if ability in ("contrary", "guarddog"):

            if rival.boosts.get("atk", 0) < 6:
                score -= 0.3

            continue

        if rival.boosts.get("atk", 0) <= -6:
            continue

        if ability == "defiant":
            score -= 0.4
            continue

        if ability == "competitive":
            score -= 0.5
            continue

        if ability == "mirrorarmor":
            score -= 0.2
            continue

        physical_moves = sum(
            1 for move in rival.moves.values()
            if move.base_power > 0
            and move.category.name == "PHYSICAL"
        )

        special_moves = sum(
            1 for move in rival.moves.values()
            if move.base_power > 0
            and move.category.name == "SPECIAL"
        )

        total = physical_moves + special_moves

        if total > 0:
            physical_ratio = physical_moves / total
        else:
            physical_ratio = (
                rival.base_stats["atk"]
                / max(
                    rival.base_stats["atk"]
                    + rival.base_stats["spa"], 1
                )
            )

        score += 0.5 * physical_ratio

    return score


def regenerator_value(pokemon, battle=None):

    if pokemon is None or pokemon.fainted:
        return 0.0

    if active_ability(pokemon, battle) != "regenerator":
        return 0.0

    missing_hp = 1.0 - pokemon.current_hp_fraction

    return max(0.0, min(1 / 3, missing_hp))



def switch_ability_value(current, replacement,
                         opponents, battle=None):

    score = intimidate_value(
        replacement, opponents, battle
    )

    score += regenerator_value(
        current, battle
    )

    score += download_value(
        replacement, opponents, battle
    )

    score += natural_cure_value(
        current, battle
    )

    score += hospitality_value(
        current, replacement, battle
    )

    return score

def estimated_defensive_stat(pokemon, stat):

    stats = pokemon.stats or {}

    value = stats.get(stat)

    if value is None:

        base = pokemon.base_stats[stat]

        value = (
            (2 * base + 31)
            * pokemon.level // 100 + 5
        )

    stage = pokemon.boosts.get(stat, 0)

    if stage >= 0:
        value *= (2 + stage) / 2
    else:
        value *= 2 / (2 - stage)

    return value


def download_value(pokemon, opponents, battle=None):

    if active_ability(pokemon, battle) != "download":
        return 0.0

    rivals = [
        rival for rival in opponents
        if rival is not None and not rival.fainted
    ]

    if not rivals:
        return 0.0

    defense = sum(
        estimated_defensive_stat(rival, "def")
        for rival in rivals
    )

    special_defense = sum(
        estimated_defensive_stat(rival, "spd")
        for rival in rivals
    )

    category = (
        "PHYSICAL"
        if defense < special_defense
        else "SPECIAL"
    )

    damaging_moves = [
        move for move in pokemon.moves.values()
        if move.base_power > 0
    ]

    if not damaging_moves:
        return 0.0

    compatible = sum(
        1 for move in damaging_moves
        if move.category.name == category
    )

    return 0.4 * compatible / len(damaging_moves)


def natural_cure_value(pokemon, battle=None):

    if pokemon is None or pokemon.fainted:
        return 0.0

    if active_ability(pokemon, battle) != "naturalcure":
        return 0.0

    status = pokemon.status

    if status is None:
        return 0.0

    values = {
        "SLP": 0.5,
        "FRZ": 0.5,
        "BRN": 0.3,
        "PAR": 0.3,
        "TOX": 0.4,
        "PSN": 0.2
    }

    return values.get(status.name, 0.0)


def hospitality_value(current, replacement,
                      battle=None):

    if battle is None:
        return 0.0

    if active_ability(replacement, battle) != "hospitality":
        return 0.0

    score = 0.0

    for ally in battle.active_pokemon:

        if ally is None or ally.fainted:
            continue

        if ally is current:
            continue

        missing_hp = 1.0 - ally.current_hp_fraction

        score += max(
            0.0, min(0.25, missing_hp)
        )

    return score

KO_BOOST_ABILITIES = {
    "moxie": "atk",
    "chillingneigh": "atk",
    "grimneigh": "spa",
    "asoneglastrier": "atk",
    "asonespectrier": "spa",
    "soulheart": "spa"
}


def highest_stat(pokemon):

    stats = pokemon.stats or {}

    values = {}

    for stat in ("atk", "def", "spa", "spd", "spe"):

        value = stats.get(stat)

        if value is None:

            value = (
                (2 * pokemon.base_stats[stat] + 31)
                * pokemon.level // 100 + 5
            )

        values[stat] = value

    return max(values, key=values.get)


def knockout_ability_value(pokemon, battle=None):

    ability = active_ability(pokemon, battle)

    if ability == "beastboost":

        stat = highest_stat(pokemon)

    elif ability in KO_BOOST_ABILITIES:

        stat = KO_BOOST_ABILITIES[ability]

    else:
        return 0.0

    stage = pokemon.boosts.get(stat, 0)

    if stage >= 6:
        return 0.0

    values = {
        "atk": 0.5,
        "spa": 0.5,
        "def": 0.3,
        "spd": 0.3,
        "spe": 0.4
    }

    score = values[stat]

    if stat in ("atk", "spa"):

        category = (
            "PHYSICAL" if stat == "atk"
            else "SPECIAL"
        )

        damaging_moves = [
            move for move in pokemon.moves.values()
            if move.base_power > 0
        ]

        if damaging_moves:

            compatible = sum(
                1 for move in damaging_moves
                if move.category.name == category
            )

            score *= compatible / len(damaging_moves)

    return score

