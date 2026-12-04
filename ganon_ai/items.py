
from ganon_ai.mechanics import active_ability
from poke_env.data import GenData
from ganon_ai.mechanics import IGNORE_ABILITIES
from ganon_ai.mechanics import IGNORE_ABILITY_MOVES
from ganon_ai.mechanics import status_blocked


def active_item(pokemon, battle=None):

    if pokemon is None:
        return None

    item = getattr(pokemon, "item", None)

    if active_ability(pokemon, battle) == "klutz":
        return None

    effects = getattr(pokemon, "effects", {})

    if any(effect.name == "EMBARGO" for effect in effects):
        return None

    if battle is not None:

        fields = getattr(battle, "fields", {})

        if any(field.name == "MAGIC_ROOM" for field in fields):
            return None

    return item


def offensive_item_modifier(pokemon, physical,
                             battle=None):

    item = active_item(pokemon, battle)

    if item == "choiceband" and physical:
        return 1.5

    if item == "choicespecs" and not physical:
        return 1.5

    return 1.0


def item_power_modifier(pokemon, physical,
                        battle=None):

    item = active_item(pokemon, battle)

    if item == "muscleband" and physical:
        return 1.1

    if item == "wiseglasses" and not physical:
        return 1.1

    return 1.0


def item_damage_modifier(pokemon, effectiveness,
                         battle=None):

    item = active_item(pokemon, battle)

    if item == "lifeorb":
        return 1.3

    if item == "expertbelt" and effectiveness > 1:
        return 1.2

    return 1.0



def defensive_item_modifier(pokemon, physical,
                            battle=None):

    item = active_item(pokemon, battle)

    if item == "assaultvest" and not physical:
        return 1.5

    if item == "eviolite":

        species = pokemon.species

        data = GenData.from_gen(9).pokedex.get(
            species, {}
        )

        if data.get("evos") or species == "dipplin":
            return 1.5

    return 1.0

def survival_item_modifier(defender, move,
                           battle=None):

    item = active_item(defender, battle)

    entry = getattr(move, "entry", {})

    if entry.get("multihit"):
        return 1.0

    if item == "focussash":

        if defender.current_hp_fraction >= 1.0:
            return 0.0

    if item == "focusband":
        return 0.9

    return 1.0

def healing_blocked(pokemon):

    return any(
        effect.name == "HEAL_BLOCK"
        for effect in pokemon.effects
    )



def recovery_after_damage(pokemon, damage,
                          battle=None, opponents=()):

    item = active_item(pokemon, battle)
    ability = active_ability(pokemon, battle)

    remaining = pokemon.current_hp_fraction - damage

    if remaining <= 0:
        return 0.0

    recovery = 0.0

    if item == "leftovers":

        recovery = 1 / 16

    elif item == "blacksludge":

        if any(
            t.name == "POISON"
            for t in pokemon.types
            if t is not None
        ):
            recovery = 1 / 16

        elif ability != "magicguard":
            return -1 / 8

    else:

        recovery = berry_recovery(
            pokemon,
            remaining,
            battle,
            opponents
        )

    if healing_blocked(pokemon):
        return 0.0

    return min(recovery, 1.0 - remaining)

def shell_bell_value(pokemon, damage_fraction,
                     battle=None):

    if active_item(pokemon, battle) != "shellbell":
        return 0.0

    if healing_blocked(pokemon):
        return 0.0

    missing_hp = 1.0 - pokemon.current_hp_fraction

    return max(
        0.0,
        min(damage_fraction / 8, missing_hp)
    )

HEALING_BERRIES = {
    "figyberry",
    "wikiberry",
    "magoberry",
    "aguavberry",
    "iapapaberry"
}


RESISTANCE_BERRIES = {
    "occaberry": "FIRE",
    "passhoberry": "WATER",
    "wacanberry": "ELECTRIC",
    "rindoberry": "GRASS",
    "yacheberry": "ICE",
    "chopleberry": "FIGHTING",
    "kebiaberry": "POISON",
    "shucaberry": "GROUND",
    "cobaberry": "FLYING",
    "payapaberry": "PSYCHIC",
    "tangaberry": "BUG",
    "chartiberry": "ROCK",
    "kasibberry": "GHOST",
    "habanberry": "DRAGON",
    "colburberry": "DARK",
    "babiriberry": "STEEL",
    "roseliberry": "FAIRY",
    "chilanberry": "NORMAL"
}


def berry_blocked(opponents, battle=None):

    for rival in opponents:

        if rival is None or rival.fainted:
            continue

        if active_ability(rival, battle) in (
            "unnerve",
            "asoneglastrier",
            "asonespectrier"
        ):
            return True

    return False


def berry_recovery(pokemon, remaining,
                   battle=None, opponents=()):

    if remaining <= 0:
        return 0.0

    if berry_blocked(opponents, battle):
        return 0.0

    if healing_blocked(pokemon):
        return 0.0

    item = active_item(pokemon, battle)
    ability = active_ability(pokemon, battle)

    recovery = 0.0

    if item == "sitrusberry":

        if remaining <= 0.5:
            recovery = 0.25

    elif item in HEALING_BERRIES:

        threshold = (
            0.5 if ability == "gluttony"
            else 0.25
        )

        if remaining <= threshold:
            recovery = 1 / 3

    if recovery > 0:

        if ability == "ripen":
            recovery *= 2

        if ability == "cheekpouch":
            recovery += 1 / 3

    return min(recovery, 1.0 - remaining)


def resistance_berry_modifier(defender, move_type,
                              effectiveness,
                              battle=None,
                              opponents=()):

    item = active_item(defender, battle)

    if item not in RESISTANCE_BERRIES:
        return 1.0

    if berry_blocked(opponents, battle):
        return 1.0

    if RESISTANCE_BERRIES[item] != move_type.name:
        return 1.0

    if effectiveness <= 1 and item != "chilanberry":
        return 1.0

    if active_ability(defender, battle) == "ripen":
        return 0.25

    return 0.5

STATUS_BERRIES = {
    "chestoberry": {"SLP"},
    "cheriberry": {"PAR"},
    "pechaberry": {"PSN", "TOX"},
    "rawstberry": {"BRN"},
    "aspearberry": {"FRZ"},
    "lumberry": {
        "SLP", "PAR", "PSN",
        "TOX", "BRN", "FRZ", "CONFUSION"
    }
}


BOOST_BERRIES = {
    "liechiberry": "atk",
    "ganlonberry": "def",
    "salacberry": "spe",
    "petayaberry": "spa",
    "apicotberry": "spd"
}


def status_berry_modifier(pokemon, status,
                          battle=None, opponents=()):

    item = active_item(pokemon, battle)

    status = getattr(
        status, "name", str(status)
    ).upper()

    if berry_blocked(opponents, battle):
        return 1.0

    if status in STATUS_BERRIES.get(item, set()):
        return 0.15

    return 1.0


def item_boost_value(pokemon, damage,
                     effectiveness, battle=None,
                     opponents=()):

    item = active_item(pokemon, battle)
    ability = active_ability(pokemon, battle)

    remaining = pokemon.current_hp_fraction - damage

    if damage <= 0 or remaining <= 0:
        return 0.0

    boosts = {}

    if item == "weaknesspolicy":

        if effectiveness > 1:
            boosts = {"atk": 2, "spa": 2}

    elif item in BOOST_BERRIES:

        if berry_blocked(opponents, battle):
            return 0.0

        threshold = (
            0.5 if ability == "gluttony"
            else 0.25
        )

        if remaining <= threshold:

            amount = 2 if ability == "ripen" else 1

            boosts[BOOST_BERRIES[item]] = amount

    values = {
        "atk": 0.5,
        "spa": 0.5,
        "def": 0.3,
        "spd": 0.3,
        "spe": 0.4
    }

    score = 0.0

    for stat, amount in boosts.items():

        if ability == "simple":
            amount *= 2

        if ability == "contrary":
            amount *= -1

        current = pokemon.boosts.get(stat, 0)

        new_stage = max(
            -6, min(6, current + amount)
        )

        score += (
            new_stage - current
        ) * values[stat]

    return score

def effective_accuracy(attacker, defender, move,
                       battle=None, target_acted=None):

    accuracy = move.accuracy
    from ganon_ai.weather import weather_accuracy, current_weather, SNOW
    from poke_env.battle import Field, Weather
    if battle is not None:
        override, always = weather_accuracy(attacker, defender, move, battle)
        if always:
            return 1.0
        if override is not None:
            accuracy = override
        if Field.GRAVITY in getattr(battle, "fields", {}):
            accuracy *= 5 / 3
        weather = current_weather(battle)
        ability = active_ability(defender, battle)
        if (ability == "sandveil" and weather == Weather.SANDSTORM) or (ability == "snowcloak" and weather in SNOW):
            accuracy *= 0.8

    entry = getattr(move, "entry", {})

    if entry.get("accuracy") is True:
        return 1.0

    if attacker is None or defender is None:
        return accuracy

    attacker_ability = active_ability(attacker, battle)
    defender_ability = active_ability(defender, battle)

    if "noguard" in (
        attacker_ability, defender_ability
    ):
        return 1.0

    accuracy_stage = attacker.boosts.get(
        "accuracy", 0
    )

    evasion_stage = defender.boosts.get(
        "evasion", 0
    )

    if getattr(move, "ignore_evasion", False):
        evasion_stage = 0

    stage = max(
        -6, min(6, accuracy_stage - evasion_stage)
    )

    if stage >= 0:
        accuracy *= (3 + stage) / 3
    else:
        accuracy *= 3 / (3 - stage)

    attacker_item = active_item(attacker, battle)
    defender_item = active_item(defender, battle)

    if attacker_item == "widelens":
        accuracy *= 1.1

    if defender_item in (
        "brightpowder", "laxincense"
    ):
        accuracy *= 0.9

    if attacker_ability == "compoundeyes":
        accuracy *= 1.3

    if attacker_ability == "hustle":

        if move.category.name == "PHYSICAL":
            accuracy *= 0.8

    accuracy = max(0.0, min(1.0, accuracy))

    if attacker_item == "zoomlens":

        if target_acted is True:
            return min(1.0, accuracy * 1.2)

        if target_acted is None and battle is not None:

            from ganon_ai.speed import acts_first
            from ganon_ai.mechanics import effective_priority

            first = acts_first(
                battle,
                attacker,
                defender,
                effective_priority(
                    attacker, move, battle
                ),
                0
            )

            boosted = min(1.0, accuracy * 1.2)

            accuracy = (
                accuracy * first
                + boosted * (1 - first)
            )

    return accuracy

def secondary_effect_blocked(attacker, defender,
                             move, battle=None):

    if move.category.name == "STATUS":
        return False

    if active_item(defender, battle) == "covertcloak":
        return True

    if active_ability(defender, battle) == "shielddust":

        ignores_ability = (
            active_ability(attacker, battle) in IGNORE_ABILITIES
            or move.id in IGNORE_ABILITY_MOVES
        )

        if ignores_ability:

            if active_item(defender, battle) != "abilityshield":
                return False

        return True

    return False


def powder_blocked(attacker, defender,
                   move, battle=None):

    if "powder" not in move.flags:
        return False

    if active_item(defender, battle) == "safetygoggles":
        return True

    if any(
        t.name == "GRASS"
        for t in defender.types
        if t is not None
    ):
        return True

    if active_ability(defender, battle) == "overcoat":

        if active_ability(attacker, battle) in IGNORE_ABILITIES:

            if active_item(defender, battle) != "abilityshield":
                return False

        return True

    return False

MENTAL_HERB_MOVES = {
    "taunt",
    "encore",
    "disable",
    "torment",
    "attract",
    "healblock"
}


def stat_drop_item_modifier(pokemon, stat,
                            amount, battle=None,
                            from_opponent=True):

    item = active_item(pokemon, battle)

    if amount >= 0:
        return amount

    if item == "clearamulet" and from_opponent:
        return 0

    if item == "whiteherb":

        current = pokemon.boosts.get(stat, 0)
        new_stage = max(-6, current + amount)

        if new_stage < 0:
            return -current

    return amount


def mental_herb_modifier(pokemon, move,
                         battle=None):

    item = active_item(pokemon, battle)

    if item != "mentalherb":
        return 1.0

    if move.id in MENTAL_HERB_MOVES:
        return 0.15

    return 1.0

def contact_damage_value(attacker, defender,
                         move, battle=None):

    if attacker is None or defender is None:
        return 0.0

    if move.base_power <= 0:
        return 0.0

    if "contact" not in move.flags:
        return 0.0

    ability = active_ability(attacker, battle)
    item = active_item(attacker, battle)

    if ability in ("magicguard", "longreach"):
        return 0.0

    if item == "protectivepads":
        return 0.0

    if item == "punchingglove":

        if "punch" in move.flags:
            return 0.0

    damage = 0.0

    if active_item(defender, battle) == "rockyhelmet":
        damage += 1 / 6

    if active_ability(defender, battle) in (
        "roughskin", "ironbarbs"
    ):
        damage += 1 / 8

    return damage


def life_orb_cost(pokemon, move, battle=None):

    if active_item(pokemon, battle) != "lifeorb":
        return 0.0

    if move.base_power <= 0:
        return 0.0

    ability = active_ability(pokemon, battle)

    if ability == "magicguard":
        return 0.0

    if ability == "sheerforce":

        for secondary in move.secondary or []:

            if any(
                key in secondary
                for key in (
                    "status",
                    "volatileStatus",
                    "boosts",
                    "self"
                )
            ):
                return 0.0

    return 0.1

def expected_orb_status(pokemon, battle=None):

    if pokemon is None or pokemon.fainted:
        return None

    if pokemon.status is not None:
        return None

    item = active_item(pokemon, battle)

    types = {
        t.name for t in pokemon.types
        if t is not None
    }

    if item == "flameorb":

        if "FIRE" in types:
            return None

        status = "BRN"

    elif item == "toxicorb":

        if "POISON" in types or "STEEL" in types:
            return None

        status = "TOX"

    else:
        return None

    if status_blocked(
        None, pokemon, status, battle
    ):
        return None

    return status


def status_residual(pokemon, battle=None):

    if pokemon is None or pokemon.fainted:
        return 0.0

    status = getattr(pokemon.status, "name", None)

    ability = active_ability(pokemon, battle)

    if status in ("PSN", "TOX"):

        if ability == "poisonheal":

            if healing_blocked(pokemon):
                return 0.0

            return -1 / 8

    if ability == "magicguard":
        return 0.0

    if status == "BRN":

        if ability == "heatproof":
            return 1 / 32

        return 1 / 16

    if status == "PSN":
        return 1 / 8

    if status == "TOX":

        counter = getattr(
            pokemon, "status_counter", 0
        )

        return min(15, counter + 1) / 16

    return 0.0


def orb_activation_value(pokemon, battle=None):

    status = expected_orb_status(
        pokemon, battle
    )

    if status is None:
        return 0.0

    ability = active_ability(pokemon, battle)

    if ability == "poisonheal" and status == "TOX":
        return 0.2

    if ability == "guts":
        return 0.15

    if ability == "toxicboost" and status == "TOX":
        return 0.15

    if ability == "quickfeet":
        return 0.1

    return -0.15

CHOICE_ITEMS = {
    "choiceband",
    "choicespecs",
    "choicescarf"
}


REMOVABLE_ITEMS = CHOICE_ITEMS | {
    "lifeorb",
    "assaultvest",
    "eviolite",
    "leftovers",
    "blacksludge",
    "focussash",
    "focusband",
    "rockyhelmet",
    "covertcloak",
    "safetygoggles",
    "clearamulet",
    "weaknesspolicy",
    "mentalherb",
    "whiteherb",
    "widelens",
    "zoomlens",
    "expertbelt"
}


def removable_item(item):

    if not item or item == "unknown_item":
        return False

    return (
        item in REMOVABLE_ITEMS
        or item.endswith("berry")
    )


def item_disruption_value(attacker, defender,
                          move, damage, battle=None):

    if move.id not in (
        "knockoff", "trick", "switcheroo"
    ):
        return 0.0

    if defender is None or defender.fainted:
        return 0.0

    if any(
        effect.name == "SUBSTITUTE"
        for effect in defender.effects
    ):
        return 0.0

    if active_ability(defender, battle) == "stickyhold":
        return 0.0

    rival_item = defender.item
    own_item = attacker.item

    accuracy = effective_accuracy(
        attacker, defender, move, battle
    )

    if move.id == "knockoff":

        if not removable_item(rival_item):
            return 0.0

        if damage <= 0:
            return 0.0

        if damage >= defender.current_hp_fraction:
            return 0.0

        return 0.4 * accuracy

    if move.id in ("trick", "switcheroo"):

        if own_item not in CHOICE_ITEMS:
            return 0.0

        if not removable_item(rival_item):
            return 0.0

        if rival_item in CHOICE_ITEMS:
            return 0.0

        moves = list(defender.moves.values())

        if not moves:
            return 0.0

        status_moves = sum(
            1 for m in moves
            if m.category.name == "STATUS"
        )

        ratio = status_moves / len(moves)

        return 0.6 * ratio * accuracy

    return 0.0

