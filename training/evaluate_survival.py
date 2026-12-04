
import asyncio

from poke_env.player import SimpleHeuristicsPlayer
from poke_env.ps_client.account_configuration import AccountConfiguration

from training.evaluate import EvaluationPlayer


BATTLES = 100


async def evaluate(name, survival):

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
    ganon.debug_switches = False

    opponent = SimpleHeuristicsPlayer(
        account_configuration=AccountConfiguration(
            name + "R", None
        ),
        battle_format="gen9randomdoublesbattle"
    )

    print("\nEvaluando:", name)
    print("Supervivencia:", survival)
    print("Pesos:", ganon.weights)

    for i in range(BATTLES):

        await ganon.battle_against(
            opponent,
            n_battles=1
        )

        if (i + 1) % 10 == 0:

            print(
                "Combates:", i + 1,
                "Victorias:", ganon.n_won_battles,
                "Win rate:",
                round(ganon.win_rate * 100, 2)
            )

    return ganon.win_rate * 100


async def main():

    previous = await evaluate(
        "GanonWithout", False
    )

    current = await evaluate(
        "GanonSurvival", True
    )

    print("\n===== RESULTADOS =====")

    print("Sin supervivencia:", previous, "%")
    print("Con supervivencia:", current, "%")

    print(
        "Diferencia:",
        round(current - previous, 2),
        "puntos porcentuales"
    )


if __name__ == "__main__":
    asyncio.run(main())
