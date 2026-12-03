
import asyncio
import json
import numpy as np

from pathlib import Path
from poke_env import AccountConfiguration
from poke_env.player import SimpleHeuristicsPlayer
from training.evaluate import EvaluationPlayer


BATTLES = 200

BEST = (
    Path(__file__).resolve().parents[1]
    / "models"
    / "ganon_best.json"
)


async def evaluate(name, tactical):

    ganon = EvaluationPlayer(
        account_configuration=AccountConfiguration(
            name, None
        ),
        battle_format="gen9randomdoublesbattle",
        max_concurrent_battles=1
    )

    data = json.loads(
        BEST.read_text(encoding="utf-8")
    )

    ganon.weights = np.array(
        data["weights"], dtype=float
    )

    ganon.contextual_switches = False
    ganon.contextual_moves = False
    ganon.tactical_enabled = tactical

    opponent = SimpleHeuristicsPlayer(
        account_configuration=AccountConfiguration(
            name + "R", None
        ),
        battle_format="gen9randomdoublesbattle",
        max_concurrent_battles=1
    )

    for i in range(BATTLES):

        await ganon.battle_against(
            opponent, n_battles=1
        )

        print(
            f"{name}: {i + 1}/{BATTLES} | "
            f"Victorias: {ganon.n_won_battles}"
        )

    if ganon.n_finished_battles != BATTLES:
        raise RuntimeError("Evaluacion incompleta")

    return ganon.n_won_battles / BATTLES * 100


async def main():

    basic = await evaluate(
        "GanonTacBasic", False
    )

    tactical = await evaluate(
        "GanonTacSmart", True
    )

    print("\n====== TACTICAL EVALUATION ======")
    print(f"Sistema basico: {basic:.2f}%")
    print(f"Sistema tactico: {tactical:.2f}%")


if __name__ == "__main__":
    asyncio.run(main())
