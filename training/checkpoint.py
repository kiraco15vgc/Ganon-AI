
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

import json
from pathlib import Path
from datetime import datetime

MODELS = Path(__file__).resolve().parents[1] / "models"

MEMORY = MODELS / "ganon_memory.json"
BEST = MODELS / "ganon_best.json"

best = json.loads(BEST.read_text(encoding="utf-8"))
current = json.loads(MEMORY.read_text(encoding="utf-8"))

date = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

backup = MODELS / f"ganon_best_backup_{date}.json"

backup.write_text(
    json.dumps(best, indent=4),
    encoding="utf-8"
)

configuration = {
    "contextual_switches": True,
    "contextual_moves": True,
    "tactical_enabled": True
}

best["configuration"] = configuration.copy()
best["evaluation_win_rate"] = 62.5
best["evaluation_battles"] = 200
best["version"] = "complete_v1"

current["configuration"] = configuration.copy()
current["evaluation_win_rate"] = 61.5
current["evaluation_battles"] = 200
current["version"] = "complete_trained_v1"

candidate = MODELS / f"ganon_candidate_{date}.json"

candidate.write_text(
    json.dumps(current, indent=4),
    encoding="utf-8"
)

BEST.write_text(
    json.dumps(best, indent=4),
    encoding="utf-8"
)

print("Mejor configuracion provisional guardada")
print("Version entrenada conservada")
print("Memoria de entrenamiento intacta")
