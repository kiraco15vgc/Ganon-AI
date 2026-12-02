import asyncio

from poke_env import AccountConfiguration
from poke_env import LocalhostServerConfiguration
from ganon_ai.agent import GanonPlayer


async def main():

    ganon = GanonPlayer(
        account_configuration=AccountConfiguration(
            "GanonAI", None
        ),
        server_configuration=LocalhostServerConfiguration,
        battle_format="gen9randomdoublesbattle",
        max_concurrent_battles=1
    )

    print("============================")
    print("       GANON-AI ONLINE")
    print("============================")
    print("Esperando combates...")

    while True:
        await ganon.accept_challenges(None, 1)


if __name__ == "__main__":
    asyncio.run(main())
