import asyncio
import argparse

from poke_env import AccountConfiguration, LocalhostServerConfiguration
from poke_env.player import SimpleHeuristicsPlayer
from ganon_ai.agent import GanonPlayer


async def train(battles=500):

    ganon = GanonPlayer(
        account_configuration=AccountConfiguration(
            "GanonTrainer", None
        ),
        server_configuration=LocalhostServerConfiguration,
        battle_format="gen9randomdoublesbattle",
        max_concurrent_battles=1
    )

    opponent = SimpleHeuristicsPlayer(
        account_configuration=AccountConfiguration(
            "TrainingBot", None
        ),
        server_configuration=LocalhostServerConfiguration,
        battle_format="gen9randomdoublesbattle",
        max_concurrent_battles=1
    )

    print("Entrenamiento iniciado")

    await ganon.battle_against(
        opponent,
        n_battles=battles
    )

    print("Entrenamiento finalizado")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--battles", type=int, default=500)
    args = parser.parse_args()
    if args.battles < 1:
        parser.error("--battles debe ser positivo")
    asyncio.run(train(args.battles))
