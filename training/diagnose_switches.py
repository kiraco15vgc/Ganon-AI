
import asyncio

from poke_env.player import SimpleHeuristicsPlayer
from poke_env.ps_client.account_configuration import AccountConfiguration

from training.evaluate import EvaluationPlayer


async def main():

    ganon = EvaluationPlayer(
        account_configuration=AccountConfiguration(
            "GanonDiag", None
        ),
        battle_format="gen9randomdoublesbattle"
    )

    ganon.contextual_switches = True
    ganon.contextual_moves = True
    ganon.tactical_enabled = True
    ganon.coordination_enabled = True
    ganon.debug_switches = True

    opponent = SimpleHeuristicsPlayer(
        account_configuration=AccountConfiguration(
            "RivalDiag", None
        ),
        battle_format="gen9randomdoublesbattle"
    )

    print("Pesos actuales:", ganon.weights)

    await ganon.battle_against(
        opponent,
        n_battles=10
    )

    print("\n--- RESULTADOS ---")
    print("Combates:", ganon.n_finished_battles)
    print("Victorias:", ganon.n_won_battles)
    print("Win rate:", ganon.win_rate * 100)


if __name__ == "__main__":
    asyncio.run(main())
