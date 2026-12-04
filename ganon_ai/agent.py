
import json
from pathlib import Path

import numpy as np
from poke_env.battle import Move, Pokemon, Target
from poke_env.player import Player
from poke_env.player.battle_order import DoubleBattleOrder
from ganon_ai.metrics import save_statistics
from ganon_ai.replays import save_battle_replay
from ganon_ai.damage import evaluate_damage
from ganon_ai.knowledge import evaluate_status
from ganon_ai.knowledge import evaluate_boosts
from ganon_ai.knowledge import evaluate_priority
from ganon_ai.reward import battle_value
from ganon_ai.strategy import danger_level
from ganon_ai.strategy import contextual_effects
from ganon_ai.tactical import knockout_before_attack
from ganon_ai.coordination import evaluate_coordination
from ganon_ai.coordination import focus_fire_value
from ganon_ai.coordination import ally_damage_adjustment
from ganon_ai.coordination import support_value
from ganon_ai.mechanics import priority_blocked
from ganon_ai.mechanics import telepathy_immunity
from ganon_ai.mechanics import switch_ability_value
from ganon_ai.mechanics import knockout_ability_value
from ganon_ai.items import shell_bell_value
from ganon_ai.strategy import estimate_stat
from ganon_ai.items import item_boost_value
from ganon_ai.mechanics import active_allies
from ganon_ai.items import powder_blocked
from ganon_ai.items import contact_damage_value
from ganon_ai.items import life_orb_cost
from ganon_ai.items import effective_accuracy
from ganon_ai.items import orb_activation_value
from ganon_ai.items import item_disruption_value
from ganon_ai.survival import survival_factor
from ganon_ai.fields import field_move_value, switch_field_value, terrain, grounded
from poke_env.battle import Field
from ganon_ai.switches import (
    switch_offensive_value,
    switch_entry_value,
    switch_preservation_value,
    repeated_switch_value
)


class GanonPlayer(Player):

    def __init__(self, **kwargs):

        super().__init__(**kwargs)

        self.memory = (
            Path(__file__).resolve().parents[1]
            / "models"
            / "ganon_memory.json"
        )

        self.memory.parent.mkdir(parents=True, exist_ok=True)

        self.weights = np.array([
            2.5, 0.6, -2.0, 0.5,
            0.5, 0.8, -0.5, -0.3,
            1.2, 0.8, 0.7
        ])

        self.learning_rate = 0.03
        self.gamma = 0.97
        self.turn_reward_scale = 0.15
        self.temperature = 0.5
        self.contextual_switches = True
        self.contextual_moves = True
        self.tactical_enabled = True
        self.coordination_enabled = True
        self.survival_enabled = True
        self.switch_matchup_enabled = True
        self.debug_switches = False
        self.history = {}
        self.recent_switches = {}
        self.games = 0
        self.wins = 0

        self.load_memory()

    def load_memory(self):

        if self.memory.exists():

            data = json.loads(
                self.memory.read_text(encoding="utf-8")
            )

            self.weights = np.array(data["weights"])

            if len(self.weights) == 8:
                self.weights = np.append(
                    self.weights, [1.2, 0.8, 0.7]
                )

            elif len(self.weights) == 10:
                self.weights = np.append(self.weights, 0.7)

            self.games = data["games"]
            self.wins = data["wins"]
            config = data.get("configuration", {})

            self.contextual_switches = config.get(
                "contextual_switches", self.contextual_switches
            )

            self.contextual_moves = config.get(
                "contextual_moves", self.contextual_moves
            )

            self.tactical_enabled = config.get(
                "tactical_enabled", self.tactical_enabled
            )
            self.coordination_enabled = config.get(
                "coordination_enabled", self.coordination_enabled
            )
            self.survival_enabled = config.get("survival_enabled", self.survival_enabled)
            self.switch_matchup_enabled = config.get("switch_matchup_enabled", self.switch_matchup_enabled)

            print("Memoria recuperada")
            print("Combates anteriores:", self.games)

    def save_memory(self):

        data = {
            "weights": self.weights.tolist(),
            "games": self.games,
            "wins": self.wins,
            "configuration": {
                "contextual_switches": self.contextual_switches,
                "contextual_moves": self.contextual_moves,
                "tactical_enabled": self.tactical_enabled,
                "coordination_enabled": self.coordination_enabled,
                "survival_enabled": self.survival_enabled,
                "switch_matchup_enabled": self.switch_matchup_enabled
            }
        }

        temporary = self.memory.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(data, indent=4), encoding="utf-8")
        temporary.replace(self.memory)

    def estimate_threat(self, pokemon, opponents):

        threat = 0.0

        for rival in opponents:

            if rival is None or rival.fainted:
                continue

            possible = [
                pokemon.damage_multiplier(t)
                for t in rival.types
                if t is not None
            ]

            for move in rival.moves.values():

                if move.base_power > 0:

                    possible.append(
                        move.base_power / 100
                        * pokemon.damage_multiplier(move)
                    )

            threat += max(possible, default=0)

        return threat
    def evaluate_order(self, battle, order, slot):

        features = np.zeros(11)
        expected_damage_hp = 0.0

        action = order.order
        pokemon = battle.active_pokemon[slot]
        opponents = battle.opponent_active_pokemon

        if isinstance(action, Move) and pokemon:

            power = action.base_power / 100


            targets = []
            # Negative target positions refer to allies. Damaging them is not
            # an offensive reward (special ally-trigger strategies are future work).
            if order.move_target < 0 and power > 0:
                features[2] += max(1.0, power)
                return features

            if order.move_target in (1, 2):

                targets = [
                    opponents[order.move_target - 1]
                ]

            elif action.id == "expandingforce" and terrain(battle) == Field.PSYCHIC_TERRAIN and grounded(pokemon, battle):
                targets = opponents
            elif action.target in (
                Target.ALL_ADJACENT,
                Target.ALL_ADJACENT_FOES,
                Target.ALL,
                Target.RANDOM_NORMAL
            ):

                targets = opponents
            if order.move_target in (1, 2) and targets:

                target = targets[0]

                if target and not target.fainted:

                    if (
                        priority_blocked(
                            pokemon, target, action, battle
                        )
                        or powder_blocked(
                            pokemon, target, action, battle
                        )
                    ):

                        features[0] = -1.0

                        return features

            

            for target in targets:
                if target and not target.fainted:

                    damage = evaluate_damage(
                        battle, pokemon, target, action
                    )

                    features[0] += damage
                    features[8] += item_disruption_value(
                        pokemon,
                        target,
                        action,
                        damage,
                        battle
                    )
                    if damage > 0:

                        features[2] += (
                            contact_damage_value(
                                pokemon,
                                target,
                                action,
                                battle
                            )
                            * effective_accuracy(
                                pokemon,
                                target,
                                action,
                                battle
                            )
                        )
                    features[9] -= item_boost_value(
                        target,
                        damage,
                        target.damage_multiplier(action),
                        battle,
                        [pokemon] + active_allies(
                            pokemon, battle
                        )
                    )

                    expected_damage_hp += (
                        damage * estimate_stat(target, "hp")
                    )

                    features[1] += (
                        damage
                        * (1 - target.current_hp_fraction)
                    )

                    features[8] += evaluate_status(
                        action,
                        target,
                        pokemon,
                        battle
                    )

                    features[10] += evaluate_priority(
                        action, target
                    )

                    if self.tactical_enabled:

                        ko = knockout_before_attack(
                            battle,
                            pokemon,
                            target,
                            action
                        )

                        features[1] += ko

                        features[9] += (
                            ko * knockout_ability_value(
                                pokemon, battle
                            )
                        )
            if expected_damage_hp > 0:
                features[2] += life_orb_cost(pokemon, action, battle)
                features[3] += shell_bell_value(
                    pokemon, expected_damage_hp / max(estimate_stat(pokemon, "hp"), 1), battle
                )

            features[9] += evaluate_boosts(
                action, pokemon, targets, battle
            )

            if self.contextual_moves:

                features[8], features[9] = contextual_effects(
                    action,
                    pokemon,
                    opponents,
                    features[8],
                    features[9],
                    battle
                )

            if order.move_target < 0 and power > 0:

                features[2] += power

            if action.target in (
                Target.ALL_ADJACENT,
                Target.ALL
            ) and power > 0:

                ally = battle.active_pokemon[1 - slot]

                if ally and not ally.fainted:

                    if not telepathy_immunity(
                        pokemon, ally, action, battle
                    ):

                        features[2] += (
                            power
                            * ally.damage_multiplier(action)
                        )

            if action.id in (
                "protect", "detect", "spikyshield"
            ):

                features[3] = (
                    self.estimate_threat(pokemon, opponents)
                    * (1 - pokemon.current_hp_fraction)
                )

            field_support, speed_control = field_move_value(battle, pokemon, action)
            features[3] += field_support
            features[4] += speed_control
            if action.id in ("icywind", "electroweb") and features[0] > 0:
                features[4] += 0.5

            if order.terastallize:
                features[7] = 1


        elif isinstance(action, Pokemon):

            if self.contextual_switches:

                new_danger = min(
                    danger_level(action, opponents, battle), 2.0
                )

                if pokemon and not pokemon.fainted:

                    old_danger = min(
                        danger_level(pokemon, opponents, battle), 2.0
                    )

                    features[5] = old_danger - new_danger

                else:

                    features[5] = -new_danger

            else:

                new_threat = self.estimate_threat(
                    action, opponents
                )

                if pokemon and not pokemon.fainted:

                    old_threat = self.estimate_threat(
                        pokemon, opponents
                    )

                    features[5] = old_threat - new_threat

                else:

                    features[5] = -new_threat
            
            if self.contextual_switches:

                features[5] += switch_ability_value(
                    pokemon,
                    action,
                    opponents,
                    battle
                )

                features[5] += orb_activation_value(
                    action, battle
                )
            
           
            
            if self.contextual_switches:
                features[5] += switch_field_value(battle, pokemon, action)

            if self.switch_matchup_enabled:
                features[5] += switch_offensive_value(
                    pokemon,
                    action,
                    opponents,
                    battle
                )

                features[5] += switch_entry_value(
                    action, battle
                )

                features[5] += switch_preservation_value(
                    pokemon,
                    action,
                    opponents,
                    battle
                )

                if pokemon is not None and not pokemon.fainted:

                    previous = self.recent_switches.get(
                        battle.battle_tag, {}
                    ).get(slot)

                    features[5] += repeated_switch_value(
                        pokemon,
                        action,
                        opponents,
                        battle,
                        previous
                    )

            features[6] = 1

        return np.clip(features, -5, 5)




    def choose_move(self, battle):

        orders = DoubleBattleOrder.join_orders(
            *battle.valid_orders
        )

        if not orders:
            return self.choose_random_move(battle)

        combined_features = []

       
        single_cache = {}
        def single_features(single, slot):
            key = (slot, single.message)
            if key not in single_cache:
                single_cache[key] = self.evaluate_order(battle, single, slot)
            return single_cache[key].copy()

        for order in orders:
            first_features = single_features(order.first_order, 0)
            second_features = single_features(order.second_order, 1)

            if self.survival_enabled:

                first = battle.active_pokemon[0]
                second = battle.active_pokemon[1]

                first_action = order.first_order.order
                second_action = order.second_order.order

                if isinstance(first_action, Move):
                    if first_action.base_power > 0 and first_features[0] > 0:

                        first_features[0] *= survival_factor(
                            battle,
                            first,
                            first_action,
                            second,
                            order.second_order
                        )

                if isinstance(second_action, Move):
                    if second_action.base_power > 0 and second_features[0] > 0:

                        second_features[0] *= survival_factor(
                            battle,
                            second,
                            second_action,
                            first,
                            order.first_order
                        )

            values = first_features + second_features


            if self.coordination_enabled:

                values[3] += evaluate_coordination(
                    battle, order
                )

                values[1] += focus_fire_value(
                    battle, order
                )

                values[2] += ally_damage_adjustment(
                    battle, order
                )

                damage_bonus, support_bonus = support_value(
                    battle, order
                )

                values[0] += damage_bonus
                values[3] += support_bonus

            combined_features.append(values)

        features = np.array(combined_features)

        scores = features @ self.weights

        scores = scores / self.temperature
        scores -= np.max(scores)

        probabilities = np.exp(scores)
        probabilities /= probabilities.sum()

        choice = np.random.choice(
            len(orders),
            p=probabilities
        )

        gradient = (
            features[choice]
            - probabilities @ features
        ) / self.temperature

        self.history.setdefault(
            battle.battle_tag, []
        ).append(
            (gradient, battle_value(battle))
        )

        if self.debug_switches:

            raw_scores = features @ self.weights

            for slot, active in enumerate(battle.active_pokemon):

                if active is None or active.fainted:
                    continue

                if battle.force_switch[slot]:
                    continue

                switch_options = []
                move_options = []

                for i, candidate in enumerate(orders):

                    single = (
                        candidate.first_order if slot == 0
                        else candidate.second_order
                    )

                    if isinstance(single.order, Pokemon):
                        switch_options.append(i)

                    elif isinstance(single.order, Move):
                        move_options.append(i)

                if not switch_options or not move_options:
                    continue

                best_switch = max(
                    switch_options,
                    key=lambda i: raw_scores[i]
                )

                best_move = max(
                    move_options,
                    key=lambda i: raw_scores[i]
                )

                print("\n--- DIAGNOSTICO DE CAMBIOS ---")
                print("Combate:", battle.battle_tag)
                print("Turno:", battle.turn)
                print("Pokemon:", active.species)
                print("Vida:", round(active.current_hp_fraction * 100, 2))

                opponents = battle.opponent_active_pokemon

                current_danger = danger_level(
                    active, opponents, battle
                )

                switch_order = (
                    orders[best_switch].first_order
                    if slot == 0
                    else orders[best_switch].second_order
                )

                replacement = switch_order.order

                new_danger = danger_level(
                    replacement, opponents, battle
                )

                print("Rivales:", [
                    rival.species
                    for rival in opponents
                    if rival is not None
                ])

                print("Peligro actual:", round(current_danger, 3))
                print("Pokemon entrante:", replacement.species)
                print("Peligro tras cambio:", round(new_danger, 3))

                print("Aportacion movimiento:",
                      np.round(features[best_move] * self.weights, 3))

                print("Aportacion cambio:",
                      np.round(features[best_switch] * self.weights, 3))


                print("Mejor cambio:", orders[best_switch].message)
                print("Puntuacion:", round(raw_scores[best_switch], 3))

                print("Mejor movimiento:", orders[best_move].message)
                print("Puntuacion:", round(raw_scores[best_move], 3))

                print("Decision final:", orders[choice].message)

        if self.switch_matchup_enabled:

            selected = orders[choice]

            for slot, single in enumerate((
                selected.first_order,
                selected.second_order
            )):

                current = battle.active_pokemon[slot]

                if current is None or current.fainted:
                    continue

                if battle.force_switch[slot]:
                    continue

                if isinstance(single.order, Pokemon):

                    self.recent_switches.setdefault(
                        battle.battle_tag, {}
                    )[slot] = (
                        battle.turn,
                        current,
                        single.order
                    )

        return orders[choice]

    def _battle_finished_callback(self, battle):

        self.recent_switches.pop(battle.battle_tag, None)


        self.games += 1

        if battle.won:

            reward = 1
            self.wins += 1

        elif battle.lost:

            reward = -1

        else:

            reward = 0

        history = self.history.pop(battle.battle_tag, [])

        if history:

            final_value = battle_value(battle)

            discounted_reward = 0.0
            next_value = final_value

            updates = []

            for i in reversed(range(len(history))):

                gradient, previous_value = history[i]

                turn_reward = (
                    next_value - previous_value
                ) * self.turn_reward_scale

                if i == len(history) - 1:
                    turn_reward += reward

                discounted_reward = (
                    turn_reward
                    + self.gamma * discounted_reward
                )

                updates.append(
                    gradient * discounted_reward
                )

                next_value = previous_value

            update = np.mean(updates, axis=0)

            self.weights += self.learning_rate * update

            self.weights = np.clip(self.weights, -5, 5)

        self.save_memory()
        save_statistics(
            self.games,
            self.wins,
            battle.won
        )
        save_battle_replay(
            battle,
            self.format,
            self.games
        )


        win_rate = self.wins / self.games * 100

        print("\n============================")
        print("       GANON-AI LEARNING")
        print("============================")
        print("Combates:", self.games)
        print("Victorias:", self.wins)
        print(f"Win rate: {win_rate:.2f}%")
        print("Pesos:", self.weights)
        print("Memoria guardada correctamente")
