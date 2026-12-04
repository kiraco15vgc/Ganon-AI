

import asyncio
import json
import sys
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

DEFAULT_CONFIG = {
    "contextual_switches": True,
    "contextual_moves": True,
    "tactical_enabled": True,
    "coordination_enabled": False,
    "survival_enabled": False,
    "switch_matchup_enabled": False
}


async def evaluate(name, data, battles):

    ganon = EvaluationPlayer(
        account_configuration=AccountConfiguration(
            name, None
        ),
        battle_format="gen9randomdoublesbattle",
        max_concurrent_battles=1
    )

    ganon.weights = np.array(
        data["weights"], dtype=float
    )

    config = DEFAULT_CONFIG.copy()
    config.update(data.get("configuration", {}))

    ganon.contextual_switches = config["contextual_switches"]
    ganon.contextual_moves = config["contextual_moves"]
    ganon.tactical_enabled = config["tactical_enabled"]
    ganon.coordination_enabled = config["coordination_enabled"]
    ganon.survival_enabled = config["survival_enabled"]
    ganon.switch_matchup_enabled = config["switch_matchup_enabled"]

    opponent = SimpleHeuristicsPlayer(
        account_configuration=AccountConfiguration(
            name + "R", None
        ),
        battle_format="gen9randomdoublesbattle",
        max_concurrent_battles=1
    )

    print("\nEvaluando:", name)
    print("Configuracion:", config)

    for i in range(battles):

        await ganon.battle_against(
            opponent, n_battles=1
        )

        if (i + 1) % 10 == 0 or i + 1 == battles:

            wins = ganon.n_won_battles
            rate = wins / (i + 1) * 100

            print(
                f"{name}: {i + 1}/{battles} | "
                f"Victorias: {wins} | "
                f"Win rate: {rate:.2f}%"
            )

    if ganon.n_finished_battles != battles:
        raise RuntimeError("Evaluacion incompleta")

    return ganon.n_won_battles / battles * 100


async def main():

    test_mode = "--test" in sys.argv
    battles = 5 if test_mode else BATTLES

    best = json.loads(
        BEST.read_text(encoding="utf-8")
    )

    original = MEMORY.read_bytes()
    current = json.loads(original.decode("utf-8-sig"))

    best["configuration"] = {
        **DEFAULT_CONFIG,
        **best.get("configuration", {})
    }

    current["configuration"] = {
        **DEFAULT_CONFIG,
        "coordination_enabled": True,
        **current.get("configuration", {})
    }

    best_rate = await evaluate(
        "GanonBest", best, battles
    )

    current_rate = await evaluate(
        "GanonCandidate", current, battles
    )

    print("\n====== GANON-AI COMPARISON ======")
    print(f"Mejor version: {best_rate:.2f}%")
    print(f"Candidata: {current_rate:.2f}%")

    if test_mode or "--apply" not in sys.argv:
        print("Evaluacion finalizada. Memoria intacta. --apply permite la restauracion antigua; revisa primero los resultados.")
        return

    date = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    if MEMORY.read_bytes() != original:
        raise RuntimeError("La memoria cambio durante la evaluacion; no se restaurara.")
    backup = MODELS / f"ganon_candidate_{date}.json"

    current["evaluation_win_rate"] = current_rate
    current["evaluation_battles"] = battles

    backup.write_text(
        json.dumps(current, indent=4),
        encoding="utf-8"
    )

    if current_rate >= best_rate + MIN_IMPROVEMENT:

        best = current.copy()
        best["version"] = date
        best_rate = current_rate

        print("Nueva mejor version aceptada")

    else:

        print("Se conserva la mejor version anterior")

    best["evaluation_win_rate"] = best_rate
    best["evaluation_battles"] = battles

    BEST.write_text(
        json.dumps(best, indent=4),
        encoding="utf-8"
    )

    current["weights"] = best["weights"]

    current["configuration"] = best.get(
        "configuration", DEFAULT_CONFIG
    ).copy()

    current.pop("evaluation_win_rate", None)
    current.pop("evaluation_battles", None)

    MEMORY.write_text(
        json.dumps(current, indent=4),
        encoding="utf-8"
    )

    print("Mejores pesos recuperados")
    print("Mejor configuracion recuperada")
    print("Historial de entrenamiento conservado")


if __name__ == "__main__":
    asyncio.run(main())
