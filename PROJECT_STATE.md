# Ganon-AI — Estado del proyecto


## Estado actual - Fase 6 completada

- Fases principales completadas: 6 de 14.
- Combates de aprendizaje: 3036.
- Victorias acumuladas: 1692.
- Win rate historico: 55.73%.
- Parametros entrenables: 11.
- Pruebas unitarias: 96.
- Mejor resultado de evaluacion: 65.50%.

## Evaluacion final de la fase 6

- Pesos anteriores: 131/200 (65.50%).
- Version de control: 120/200 (60%).
- Pesos nuevos: 115/200 (57.50%).

Se seleccionan provisionalmente los pesos anteriores,
conservando las nuevas mecanicas y el historial.

## Siguiente fase

Fase 7: Inteligencia contextual avanzada.


## Hoja de ruta (numeración de planificación actual)
- [x] 1. IA capaz de combatir
- [x] 2. Aprendizaje básico
- [x] 3. Conocimiento de movimientos
- [x] 4. Evaluación y checkpoints
- [x] 5. Aprendizaje por turnos
- [ ] 6. Habilidades, objetos, clima y campos: implementación inicial revisada; falta validación real
- [ ] 7. Inteligencia contextual avanzada
- [ ] 8. Predicción del rival
- [ ] 9. Simulación de futuros turnos
- [ ] 10. Red neuronal
- [ ] 10.1. Aprendizaje por imitación
- [ ] 11. Self-Play
- [ ] 12. Especialización competitiva VGC
- [ ] 13. Aprendizaje contra jugadores reales en entornos autorizados
- [ ] 14. Entrenamiento masivo y paralelo

## Siguiente paso
Arrancar Showdown local, ejecutar `python -m training.evaluate_phase6 --smoke`, luego `python -m training.evaluate_phase6 --battles 200`. Si se dispone del checkpoint exacto de 2.036 combates, añadir `--reference` con su ruta. Revisar resultados antes de promover pesos o entrenar. Los pesos iniciales de 2.536 combates se incluyen como `models/ganon_phase6_input.json`.

## Límites
El modelo sigue siendo heurístico y aproximado, no un simulador exacto. Los movimientos de apoyo y cambios tienen coeficientes experimentales. El cálculo de KO no predice todavía la selección real de objetivos, ni todos los efectos de teracristalización. No están implementadas todas las interacciones especiales, semillas de terreno, Púas Tóxicas y Red Viscosa ni todos los efectos de campos secundarios. No se ha medido una mejora de win rate ni de tiempo de ejecución. La fase 7 y las megaevoluciones/Champions quedan fuera de esta entrega.
