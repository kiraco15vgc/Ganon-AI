import asyncio

from poke_env import AccountConfiguration
from poke_env.player import SimpleHeuristicsPlayer
from ganon_ai.agent import GanonPlayer


async def train():

    ganon = GanonPlayer(
        account_configuration=AccountConfiguration(
            "GanonTrainer", None
        ),
        battle_format="gen9randomdoublesbattle",
        max_concurrent_battles=1
    )

    opponent = SimpleHeuristicsPlayer(
        account_configuration=AccountConfiguration(
            "TrainingBot", None
        ),
        battle_format="gen9randomdoublesbattle",
        max_concurrent_battles=1
    )

    print("Entrenamiento iniciado")

    await ganon.battle_against(
        opponent,
        n_battles=100
    )

    print("Entrenamiento finalizado")


if __name__ == "__main__":
    asyncio.run(train())
