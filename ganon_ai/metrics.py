
import csv
from pathlib import Path
from datetime import datetime

HISTORY = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "training_history.csv"
)


def save_statistics(games, wins, won):

    HISTORY.parent.mkdir(parents=True, exist_ok=True)

    new_file = not HISTORY.exists() or HISTORY.stat().st_size == 0

    with HISTORY.open(
        "a", newline="", encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        if new_file:

            writer.writerow([
                "date", "games", "wins", "win_rate"
            ])

            previous_games = games - 1
            previous_wins = wins - int(bool(won))

            if previous_games > 0:

                writer.writerow([
                    datetime.now().isoformat(),
                    previous_games,
                    previous_wins,
                    previous_wins / previous_games * 100
                ])

        writer.writerow([
            datetime.now().isoformat(),
            games,
            wins,
            wins / games * 100
        ])

