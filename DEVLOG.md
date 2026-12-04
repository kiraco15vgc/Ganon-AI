# Ganon-AI - Development Log

## Phase 1 - Initial setup

- Created the GitHub repository.
- Created the project folders and files.
- Installed Python 3.13.
- Configured the virtual environment.
- Installed poke-env 0.17.0.
- Configured requirements.txt.

## Phase 2 - First functional AI

- Configured the local Pokémon Showdown server.
- Developed the GanonPlayer agent.
- Implemented basic strategic decision-making.
- Completed the first battle against Ganon-AI.
- Implemented persistent learning memory.
- Developed the automatic training script.

## Phase 3 - Automatic training and analytics

- Completed the first 100 automated battles.
- Verified persistent learning and weight updates.
- Implemented battle statistics tracking.
- Implemented automatic replay storage by format.
- Developed a real-time training dashboard.
- Integrated an advanced damage estimation system.

## Phase 4 - Analytics and battle improvements

- Implemented automatic battle statistics.
- Implemented replay storage by battle format.
- Created a replay index.
- Developed a real-time training dashboard.
- Integrated an advanced damage estimation system.

## Phase 5 - Strategic knowledge and model evaluation

- Expanded the learning system from 8 to 11 parameters.
- Implemented status effects, stat boosts and move priority.
- Developed independent model evaluation.
- Balanced strategic decision weights.
- Implemented model checkpoints.
- Implemented automatic candidate evaluation and rollback.

## Phase 6 - Contextual and tactical intelligence

- Implemented turn-based reinforcement learning.
- Implemented contextual switching.
- Implemented contextual status and stat boost decisions.
- Developed effective speed calculation.
- Implemented knockout probability estimation.
- Added unit tests for speed and tactical systems.
- Completed 500 battles with all strategic systems enabled.
- Achieved a 57.60% training session win rate.

## Phase 7 - Global evaluation and model configuration

- Implemented global model evaluation.
- Added strategic configuration to model checkpoints.
- Implemented configuration restoration.
- Added safe comparison test mode.
- Preserved training history and model candidates.

## Phase 8 - Team coordination

- Implemented intelligent protection.
- Implemented coordinated attacks.
- Implemented friendly fire prevention.
- Implemented support move coordination.
- Completed 1,336 training battles.
- Preserved previous model after candidate evaluation.

## Revisión de fase 6 (hoja de ruta actual)

- Recuperado el alcance de clima y terrenos, que faltaba en el ZIP de entrada.
- Corregida la indentación de la valoración de movimientos de estado y apoyo.
- Corregido el cálculo de velocidad cuando el atacante es el rival.
- Incorporadas interacciones de clima/terreno en la estimación táctica; el cálculo directo conserva los multiplicadores de poke-env sin duplicarlos.
- Añadida penalización explícita de ataques directos contra aliados.
- Reutilizadas características de acciones individuales dentro de cada decisión doble.
- Persistencia atómica de memoria y configuración completa; comparación no destructiva por defecto.
- 96 pruebas offline correctas; validación en Showdown pendiente. Los 11 pesos y los contadores de 2.536 combates/1.396 victorias no se han alterado.
