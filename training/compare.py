
import asyncio
import json
import numpy as np

from pathlib import Path
from datetime import datetime
from poke_env import AccountConfiguration
from poke_env.player import SimpleHeuristicsPlayer
from training.evaluate import EvaluationPlayer


MODELS = Path(__file__).resolve().parents[1] / "models"

MEMORY = MODELS / "ganon_memory.json"
BEST = MODELS / "ganon_best.json"

BATTLES = 200
MIN_IMPROVEMENT = 10.0


async def evaluate(name, weights):

    ganon = EvaluationPlayer(
        account_configuration=AccountConfiguration(
            name, None
        ),
        battle_format="gen9randomdoublesbattle",
        max_concurrent_battles=1
    )

    ganon.weights = np.array(weights, dtype=float)

    opponent = SimpleHeuristicsPlayer(
        account_configuration=AccountConfiguration(
            name + "R", None
        ),
        battle_format="gen9randomdoublesbattle",
        max_concurrent_battles=1
    )

    print("Evaluando:", name)

    for i in range(BATTLES):

        await ganon.battle_against(
            opponent, n_battles=1
        )

        if (i + 1) % 10 == 0:

            print(
                f"{name}: {i + 1}/{BATTLES} | "
                f"Victorias: {ganon.n_won_battles}"
            )

    if ganon.n_finished_battles != BATTLES:
        raise RuntimeError("Evaluacion incompleta")

    return ganon.n_won_battles / BATTLES * 100


async def main():

    current = json.loads(
        MEMORY.read_text(encoding="utf-8")
    )

    best = json.loads(
        BEST.read_text(encoding="utf-8")
    )

    best_rate = await evaluate(
        "GanonBestEval", best["weights"]
    )

    current_rate = await evaluate(
        "GanonCandEval", current["weights"]
    )

    print("\n====== GANON-AI COMPARISON ======")

    print(f"Mejor version: {best_rate:.2f}%")
    print(f"Candidata: {current_rate:.2f}%")

    date = datetime.now().strftime("%Y%m%d_%H%M%S")

    backup = MODELS / f"ganon_candidate_{date}.json"

    backup.write_text(
        json.dumps(current, indent=4),
        encoding="utf-8"
    )

    if current_rate >= best_rate + MIN_IMPROVEMENT:

        best = current.copy()

        best["evaluation_win_rate"] = current_rate
        best["evaluation_battles"] = BATTLES
        best["version"] = date

        print("Nueva mejor version aceptada")

    else:

        best["evaluation_win_rate"] = best_rate
        best["evaluation_battles"] = BATTLES

        print("Se conserva la mejor version anterior")

    BEST.write_text(
        json.dumps(best, indent=4),
        encoding="utf-8"
    )

    current["weights"] = best["weights"]

    MEMORY.write_text(
        json.dumps(current, indent=4),
        encoding="utf-8"
    )

    print("Mejores pesos preparados para entrenar")
    print("Historial de entrenamiento conservado")


if __name__ == "__main__":
    asyncio.run(main())
