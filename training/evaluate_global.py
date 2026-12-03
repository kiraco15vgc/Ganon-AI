
import asyncio
import json
import numpy as np

from pathlib import Path
from poke_env import AccountConfiguration
from poke_env.player import SimpleHeuristicsPlayer
from training.evaluate import EvaluationPlayer


BATTLES = 200

MODELS = Path(__file__).resolve().parents[1] / "models"

BEST = MODELS / "ganon_best.json"
MEMORY = MODELS / "ganon_memory.json"


async def evaluate(name, weights, complete):

    ganon = EvaluationPlayer(
        account_configuration=AccountConfiguration(
            name, None
        ),
        battle_format="gen9randomdoublesbattle",
        max_concurrent_battles=1
    )

    ganon.weights = np.array(weights, dtype=float)

    ganon.contextual_switches = complete
    ganon.contextual_moves = complete
    ganon.tactical_enabled = True

    opponent = SimpleHeuristicsPlayer(
        account_configuration=AccountConfiguration(
            name + "R", None
        ),
        battle_format="gen9randomdoublesbattle",
        max_concurrent_battles=1
    )

    print("\nEvaluando:", name)

    for i in range(BATTLES):

        await ganon.battle_against(
            opponent, n_battles=1
        )

        if (i + 1) % 10 == 0:

            wins = ganon.n_won_battles
            rate = wins / (i + 1) * 100

            print(
                f"{name}: {i + 1}/{BATTLES} | "
                f"Victorias: {wins} | "
                f"Win rate: {rate:.2f}%"
            )

    if ganon.n_finished_battles != BATTLES:
        raise RuntimeError("Evaluacion incompleta")

    return ganon.n_won_battles / BATTLES * 100


async def main():

    best = json.loads(
        BEST.read_text(encoding="utf-8")
    )

    current = json.loads(
        MEMORY.read_text(encoding="utf-8")
    )

    tactical = await evaluate(
        "GanonTactical",
        best["weights"],
        False
    )

    complete = await evaluate(
        "GanonComplete",
        best["weights"],
        True
    )

    learned = await evaluate(
        "GanonLearned",
        current["weights"],
        True
    )

    print("\n====== GLOBAL EVALUATION ======")

    print(f"Tactica anterior: {tactical:.2f}%")
    print(f"Completa anterior: {complete:.2f}%")
    print(f"Completa entrenada: {learned:.2f}%")

    print("\nMemoria de entrenamiento intacta")


if __name__ == "__main__":
    asyncio.run(main())
