# Ganon-AI
Competitive Pokémon VGC AI using reinforcement learning and self-play.

## Fase 6 — instalación y verificación

Descomprime el ZIP en una carpeta nueva. Si ya tienes un repositorio, haz una copia de seguridad antes de copiar los archivos; conserva `.git`, `.venv` y tus replays locales. La entrega excluye esos directorios para evitar duplicados y dependencias de Windows no portables.

Desde PowerShell, en la raíz del proyecto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Con el servidor local de Pokémon Showdown funcionando en el puerto 8000:

```powershell
python -m training.evaluate_phase6 --smoke
python -m training.evaluate_phase6 --battles 200
```

Las evaluaciones congelan los pesos y comprueban que no se modifica `models/ganon_memory.json`. No entrenes simultáneamente. `--reference RUTA` compara un checkpoint anterior con los mismos módulos activados. El ZIP no contenía el checkpoint exacto de 2.036 combates: si conservas la copia de tu carpeta personal, puedes usarla. La comparación de control desactiva supervivencia y cambios avanzados, no revierte todas las correcciones de código. Los equipos aleatorios no están emparejados.

Una vez revisados los resultados:

```powershell
python -m training.train --battles 500
```

Panel local:

```powershell
python -m streamlit run analysis/dashboard.py --server.address 127.0.0.1
```

El comparador antiguo `training.compare` ya no restaura pesos por defecto. No utilices `--apply` sin revisar el resultado y guardar una copia. Consulta `PROJECT_STATE.md` y `docs/PHASE6.md` para los cambios y límites.
