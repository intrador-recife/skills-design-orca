#!/usr/bin/env python3
"""Registro de pareceres para não repetir review.

pareceres.py buscar|abrir|concluir --repo R --alvo T --fase F --rev REV [--escopo E] [--texto T]
buscar: 0 = concluído, 3 = em andamento (menos de 24 h), 4 = nenhum.  abrir: 3 se já existir.
"""
import argparse, fcntl, json, os, sys, time
from pathlib import Path

ARQ = Path(os.environ.get('UI_PARECERES') or Path(__file__).resolve().parent.parent / 'estado/pareceres.jsonl')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('acao', choices=['buscar', 'abrir', 'concluir'])
    for c in ('repo', 'alvo', 'fase', 'rev'):
        p.add_argument('--' + c, required=True)
    p.add_argument('--escopo', default='')
    p.add_argument('--texto', default='')
    a = p.parse_args()
    chave = [a.repo.lower(), a.alvo, a.fase, a.rev, a.escopo]
    ARQ.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with open(ARQ, 'a+') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        atual = next((r for r in reversed([json.loads(l) for l in f if l.strip()]) if r['chave'] == chave), None)
        vivo = atual and (atual['estado'] == 'concluido' or time.time() - atual['ts'] < 86400)
        codigo = 4 if not vivo else 0 if atual['estado'] == 'concluido' else 3
        if a.acao == 'buscar' or (a.acao == 'abrir' and vivo):
            print(json.dumps(atual if vivo else None, ensure_ascii=False))
            return codigo if a.acao == 'buscar' else 3
        r = {'chave': chave, 'estado': 'concluido' if a.acao == 'concluir' else 'aberto', 'ts': time.time(), 'texto': a.texto}
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
    return 0


sys.exit(main())
