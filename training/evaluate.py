
import asyncio
import numpy as np

from poke_env import AccountConfiguration
from poke_env.player import SimpleHeuristicsPlayer
from ganon_ai.agent import GanonPlayer


BATTLES = 100

INITIAL_WEIGHTS = np.array([
    2.5, 0.6, -2.0, 0.5,
    0.5, 0.8, -0.5, -0.3,
    1.2, 0.8, 0.7
])



class EvaluationPlayer(GanonPlayer):

    def _battle_finished_callback(self, battle):

        self.recent_switches.pop(battle.battle_tag, None)

        self.history.pop(battle.battle_tag, None)



async def evaluate(name, mode):

    ganon = EvaluationPlayer(
        account_configuration=AccountConfiguration(
            name, None
        ),
        battle_format="gen9randomdoublesbattle",
        max_concurrent_battles=1
    )

    if mode == "initial":
        ganon.weights = INITIAL_WEIGHTS.copy()

    elif mode == "basic":
        ganon.weights[8:] = 0
    elif mode == "balanced":
        ganon.weights[0] = 5.0
        ganon.weights[8] = 0.3
        ganon.weights[9] = 0.2
        ganon.weights[10] = 0.3

    elif mode == "initial_basic":
        ganon.weights = INITIAL_WEIGHTS.copy()
        ganon.weights[8:] = 0

    opponent = SimpleHeuristicsPlayer(
        account_configuration=AccountConfiguration(
            name + "Rival", None
        ),
        battle_format="gen9randomdoublesbattle",
        max_concurrent_battles=1
    )

    await ganon.battle_against(
        opponent,
        n_battles=5
    )

    wins = ganon.n_won_battles
    games = ganon.n_finished_battles

    rate = wins / games * 100 if games else 0

    return wins, games, rate


async def main():

    results = {}

    results["Basica inicial"] = await evaluate(
        "GanonInit", "initial_basic"
    )

    results["Basica entrenada"] = await evaluate(
        "GanonBasic", "basic"
    )

    results["Version equilibrada"] = await evaluate(
        "GanonBalanced", "balanced"
    )

    print("\n====== GANON-AI EVALUATION ======")

    for name, result in results.items():

        wins, games, rate = result

        print(
            f"{name}: {wins}/{games} - {rate:.2f}%"
    )


if __name__ == "__main__":
    asyncio.run(main())
