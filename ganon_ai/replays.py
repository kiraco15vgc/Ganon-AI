
from pathlib import Path
from datetime import datetime
from html import escape

REPLAYS = Path(__file__).resolve().parents[1] / "replays"


def get_category(battle_format):

    battle_format = battle_format.lower()

    if "vgc" in battle_format:
        return "VGC"

    if "random" in battle_format:

        if "double" in battle_format:
            return "Random_Doubles"

        return "Random_Battle"

    return "Otros"


def save_battle_replay(battle, battle_format, games):

    category = get_category(battle_format)

    folder = REPLAYS / category
    folder.mkdir(parents=True, exist_ok=True)

    if battle.won:
        result = "Victoria"

    elif battle.lost:
        result = "Derrota"

    else:
        result = "Empate"

    date = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

    filename = f"{games:06d}_{result}_{date}.html"

    path = folder / filename

    battle.save_replay(path)

    update_index()

    print("Replay guardada:", path)


def update_index():

    content = [
        "<html>",
        "<head>",
        "<meta charset='UTF-8'>",
        "<title>Ganon-AI Replays</title>",
        "</head>",
        "<body>",
        "<h1>GANON-AI - Replays</h1>"
    ]

    for folder in sorted(REPLAYS.iterdir()):

        if not folder.is_dir():
            continue

        content.append(f"<h2>{escape(folder.name)}</h2>")
        content.append("<ul>")

        for file in sorted(folder.glob("*.html"), reverse=True):

            link = file.relative_to(REPLAYS).as_posix()

            content.append(
                f'<li><a href="{escape(link)}">'
                f'{escape(file.stem)}</a></li>'
            )

        content.append("</ul>")

    content.append("</body></html>")

    (REPLAYS / "index.html").write_text(
        "\n".join(content),
        encoding="utf-8"
    )
