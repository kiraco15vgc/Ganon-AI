"""Read-only benchmark for phase 6. Requires local Showdown on port 8000."""
import argparse
import asyncio
import hashlib
import json
from datetime import datetime
from pathlib import Path
import numpy as np
from poke_env import AccountConfiguration, LocalhostServerConfiguration
from poke_env.player import SimpleHeuristicsPlayer
from training.evaluate import EvaluationPlayer

ROOT = Path(__file__).resolve().parents[1]
MEMORY = ROOT / 'models' / 'ganon_memory.json'
FLAGS = ('contextual_switches', 'contextual_moves', 'tactical_enabled',
         'coordination_enabled', 'survival_enabled', 'switch_matchup_enabled')


def load_weights(path):
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    weights = np.asarray(data['weights'], dtype=float)
    if weights.shape != (11,) or not np.isfinite(weights).all():
        raise ValueError(f'Checkpoint incompatible: {path} (se requieren 11 pesos finitos)')
    return weights


async def evaluate(name, weights, battles, advanced=True):
    ganon = EvaluationPlayer(account_configuration=AccountConfiguration(name, None),
                            server_configuration=LocalhostServerConfiguration,
                            battle_format='gen9randomdoublesbattle', max_concurrent_battles=1)
    opponent = SimpleHeuristicsPlayer(account_configuration=AccountConfiguration(name+'R', None),
                                      server_configuration=LocalhostServerConfiguration,
                                      battle_format='gen9randomdoublesbattle', max_concurrent_battles=1)
    ganon.weights = weights.copy()
    for flag in FLAGS:
        setattr(ganon, flag, True)
    ganon.survival_enabled = ganon.switch_matchup_enabled = advanced
    ganon.debug_switches = False
    try:
        for i in range(battles):
            await ganon.battle_against(opponent, n_battles=1)
            if (i+1) % 25 == 0 or i+1 == battles:
                print(f'{name}: {i+1}/{battles} | Victorias: {ganon.n_won_battles} | {100*ganon.n_won_battles/(i+1):.2f}%')
        if ganon.n_finished_battles != battles or not np.array_equal(ganon.weights, weights):
            raise RuntimeError('Evaluacion incompleta o pesos modificados')
        return {'games': battles, 'wins': ganon.n_won_battles,
                'win_rate': 100*ganon.n_won_battles/battles,
                'configuration': {flag:getattr(ganon,flag) for flag in FLAGS},
                'weights':weights.tolist()}
    finally:
        for player in (ganon,opponent):
            await player.ps_client.stop_listening()


async def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--battles',type=int,default=200,help='Combates por variante')
    parser.add_argument('--smoke',action='store_true',help='5 combates, solo version completa')
    parser.add_argument('--reference',type=Path,help='Checkpoint previo; mismos modulos que el actual')
    args=parser.parse_args()
    if args.battles < 1: parser.error('--battles debe ser positivo')
    original=MEMORY.read_bytes()
    current=load_weights(MEMORY)
    variants=[('Fase6Completa',current,True)]
    if not args.smoke:
        variants.insert(0,('Fase6Control',current,False))
        if args.reference:
            variants.insert(0,('Fase6PesosPrev',load_weights(args.reference),True))
    results={}
    try:
        for name,weights,advanced in variants:
            results[name]=await evaluate(name,weights,5 if args.smoke else args.battles,advanced)
    finally:
        if MEMORY.read_bytes()!=original:
            raise RuntimeError('La memoria cambio durante la evaluacion. No entrenes simultaneamente.')
    report={'timestamp':datetime.now().isoformat(),'memory_sha256':hashlib.sha256(original).hexdigest(),
            'format':'gen9randomdoublesbattle','opponent':'SimpleHeuristicsPlayer','results':results,
            'note':'El control usa el mismo codigo corregido, sin supervivencia ni cambios avanzados. Equipos aleatorios no emparejados. No mide la mejora respecto a todo el codigo antiguo.'}
    folder=ROOT/'data'/'evaluations';folder.mkdir(parents=True,exist_ok=True)
    path=folder/f'phase6_{datetime.now():%Y%m%d_%H%M%S_%f}.json'
    path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    for name,result in results.items(): print(f'{name}: {result["wins"]}/{result["games"]} ({result["win_rate"]:.2f}%)')
    print('Memoria intacta. Informe:',path)


if __name__=='__main__': asyncio.run(main())
