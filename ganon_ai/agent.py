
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
from ganon_ai.knowledge import evaluate_status
from ganon_ai.knowledge import evaluate_boosts
from ganon_ai.knowledge import evaluate_priority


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
        self.temperature = 0.5

        self.history = {}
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

            print("Memoria recuperada")
            print("Combates anteriores:", self.games)

    def save_memory(self):

        data = {
            "weights": self.weights.tolist(),
            "games": self.games,
            "wins": self.wins
        }

        self.memory.write_text(
            json.dumps(data, indent=4),
            encoding="utf-8"
        )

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

        action = order.order
        pokemon = battle.active_pokemon[slot]
        opponents = battle.opponent_active_pokemon

        if isinstance(action, Move) and pokemon:

            power = action.base_power / 100

            stab = 1.5 if action.type in pokemon.types else 1

            targets = []

            if order.move_target in (1, 2):

                targets = [
                    opponents[order.move_target - 1]
                ]

            elif action.target in (
                Target.ALL_ADJACENT,
                Target.ALL_ADJACENT_FOES,
                Target.ALL,
                Target.RANDOM_NORMAL
            ):

                targets = opponents

            for target in targets:
                if target and not target.fainted:

                    damage = evaluate_damage(
                        battle, pokemon, target, action
                    )

                    features[0] += damage

                    features[1] += (
                        damage
                        * (1 - target.current_hp_fraction)
                    )

                    features[8] += evaluate_status(
                        action, target
                    )

                    features[10] += evaluate_priority(
                        action, target
                    )

            features[9] = evaluate_boosts(
                action, pokemon, targets
            )

            if order.move_target < 0 and power > 0:

                features[2] += power

            if action.target in (
                Target.ALL_ADJACENT,
                Target.ALL
            ) and power > 0:

                ally = battle.active_pokemon[1 - slot]

                if ally and not ally.fainted:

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

            if action.id in (
                "tailwind", "trickroom",
                "icywind", "electroweb"
            ):

                features[4] = 1

            if order.terastallize:
                features[7] = 1

        elif isinstance(action, Pokemon):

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

            features[6] = 1

        return np.clip(features, -5, 5)

    def choose_move(self, battle):

        orders = DoubleBattleOrder.join_orders(
            *battle.valid_orders
        )

        if not orders:
            return self.choose_random_move(battle)

        features = np.array([

            self.evaluate_order(
                battle, order.first_order, 0
            )

            + self.evaluate_order(
                battle, order.second_order, 1
            )

            for order in orders
        ])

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
        ).append(gradient)

        return orders[choice]

    def _battle_finished_callback(self, battle):

        self.games += 1

        if battle.won:

            reward = 1
            self.wins += 1

        elif battle.lost:

            reward = -1

        else:

            reward = 0

        gradients = self.history.pop(
            battle.battle_tag, []
        )

        if gradients:

            update = np.mean(gradients, axis=0)

            self.weights += (
                self.learning_rate
                * reward
                * update
            )

            self.weights = np.clip(
                self.weights, -5, 5
            )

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
