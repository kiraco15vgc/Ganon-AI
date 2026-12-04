
import asyncio

from poke_env.player import SimpleHeuristicsPlayer
from poke_env.ps_client.account_configuration import AccountConfiguration

from training.evaluate import EvaluationPlayer


BATTLES = 100


async def evaluate(name, survival, matchup):

    ganon = EvaluationPlayer(
        account_configuration=AccountConfiguration(
            name, None
        ),
        battle_format="gen9randomdoublesbattle"
    )

    ganon.contextual_switches = True
    ganon.contextual_moves = True
    ganon.tactical_enabled = True
    ganon.coordination_enabled = True

    ganon.survival_enabled = survival
    ganon.switch_matchup_enabled = matchup
    ganon.debug_switches = False

    opponent = SimpleHeuristicsPlayer(
        account_configuration=AccountConfiguration(
            name + "R", None
        ),
        battle_format="gen9randomdoublesbattle"
    )

    print("\n============================")
    print("Evaluando:", name)
    print("Supervivencia:", survival)
    print("Cambios avanzados:", matchup)
    print("Pesos:", ganon.weights)
    print("============================")

    for i in range(BATTLES):

        await ganon.battle_against(
            opponent,
            n_battles=1
        )

        if (i + 1) % 10 == 0 or i + 1 == BATTLES:

            print(
                "Combates:", i + 1,
                "Victorias:", ganon.n_won_battles,
                "Win rate:",
                round(ganon.win_rate * 100, 2)
            )

    if ganon.n_finished_battles != BATTLES:
        raise RuntimeError(
            "Numero de combates incorrecto"
        )

    return ganon.win_rate * 100


async def main():

    results = {}

    results["Referencia"] = await evaluate(
        "GanonBase", False, False
    )

    results["Supervivencia"] = await evaluate(
        "GanonSurv", True, False
    )

    results["Cambios avanzados"] = await evaluate(
        "GanonSwitch", False, True
    )

    results["Completa"] = await evaluate(
        "GanonFull", True, True
    )

    print("\n===== RESULTADOS FINALES =====")

    for name, result in results.items():

        difference = result - results["Referencia"]

        print(
            name,
            ":", round(result, 2), "%",
            "| Diferencia:",
            round(difference, 2)
        )

    best = max(results, key=results.get)

    print("\nMejor resultado:", best)
    print("Win rate:", results[best], "%")


if __name__ == "__main__":
    asyncio.run(main())
