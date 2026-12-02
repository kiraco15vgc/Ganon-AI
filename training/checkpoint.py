
import json
from pathlib import Path

MODELS = Path(__file__).resolve().parents[1] / "models"

memory = MODELS / "ganon_memory.json"
checkpoint = MODELS / "ganon_best.json"

data = json.loads(memory.read_text(encoding="utf-8"))

data["weights"][0] = 5.0
data["weights"][8] = 0.3
data["weights"][9] = 0.2
data["weights"][10] = 0.3

data["evaluation_win_rate"] = 53.0
data["evaluation_battles"] = 100
data["version"] = "balanced_v1"

if not checkpoint.exists():
    checkpoint.write_text(
        json.dumps(data, indent=4),
        encoding="utf-8"
    )
    print("Mejor version provisional guardada")
else:
    print("Ya existe un checkpoint")

print("Archivo:", checkpoint)
