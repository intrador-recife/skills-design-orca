#!/usr/bin/env python3
"""Mantém o bloco ORCA_UI_POLICY no SOUL.md dos bots locais elegíveis.

checar             precheck: 0 = há trabalho, 10 = sem mudanças, 20 = falha
plano              simulação em JSON; não grava nada
aplicar [--bot ID] grava; sem piloto validado, exige --bot
validar ID CAMPO TEXTO   CAMPO: comunicacao | comportamento (este libera a distribuição)
excluir ID MOTIVO  nunca tocar neste bot (terceiros, pedido do proprietário)
reverter ID        desfaz só o bloco gravado por este script
concluir           marca o trabalho restante como já relatado (não acorda de novo por 24 h)
                   e os hosts e bots remotos vistos agora como conhecidos
"""
import fcntl, hashlib, json, os, re, stat, subprocess, sys, tempfile, time
from contextlib import contextmanager
from pathlib import Path

SEM_MUDANCAS, FALHA, OCUPADO = 10, 20, 30
FALHAS_PARA_ACORDAR = 24         # 2 h de ciclos de 5 min
CICLOS_POR_DIA = 288
ESPERA_CONVERSA = 30 * 60        # tempo para a conversa já acordada resolver, antes de acordar outra
REPETIR_RELATO = 24 * 3600
VERSAO = '2.0.0'
FIM = '<!-- END ORCA_UI_POLICY -->'
BLOCO = re.compile(r'<!-- BEGIN ORCA_UI_POLICY v[\d.]+ -->.*?<!-- END ORCA_UI_POLICY -->', re.S)
INICIAL = re.compile(r'^Describe .+ here: what it is for, how it talks, and what it must never do\.$')
REMOTO = ('server', 'client', 'computer', 'host', 'environment')


class Erro(Exception):
    pass


def sha(texto):
    return hashlib.sha256(texto.encode()).hexdigest()


class Config:
    def __init__(self, base=None, cli=None):
        skill = Path(__file__).resolve().parent.parent
        self.base = Path(base) if base else skill.parents[1]      # pasta deste bot
        self.raiz = self.base.parent                              # bots deste perfil
        self.estado = self.base / 'skills/ui-colaboracao/estado' if base else skill / 'estado'
        self.politica = skill / 'politica.md'
        self.cli = cli or str(Path.home() / '.config/orca/cli/bin/orca')


def ler_regular(caminho, limite=1_000_000):
    """Lê sem seguir links; exige arquivo regular, do próprio usuário e sem hard links."""
    fd = os.open(caminho, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as f:
        st = os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_nlink != 1 or st.st_size > limite:
            raise Erro('arquivo não regular, de outro dono, com hard link ou grande demais')
        return f.read().decode('utf-8'), st


def gravar_atomico(caminho, texto, modo, esperado=None):
    fd, tmp = tempfile.mkstemp(dir=caminho.parent, prefix='.ui-policy-')
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(texto.encode())
            os.fchmod(f.fileno(), modo)
            f.flush()
            os.fsync(f.fileno())
        if esperado is not None and sha(ler_regular(caminho)[0]) != esperado:
            raise Erro('o arquivo mudou durante a operação; nada foi gravado')
        os.replace(tmp, caminho)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def carregar(cfg):
    p = cfg.estado / 'registro.json'
    if not p.exists():
        return {'bots': {}, 'piloto': None, 'relatado': None}
    return json.loads(p.read_text())


def salvar(cfg, reg):
    gravar_atomico(cfg.estado / 'registro.json', json.dumps(reg, ensure_ascii=False, indent=1, sort_keys=True), 0o600)


@contextmanager
def trava(cfg):
    cfg.estado.mkdir(mode=0o700, parents=True, exist_ok=True)
    with open(cfg.estado / 'trava', 'w') as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit(OCUPADO)
        yield


def inventario(cfg):
    env = {'HOME': str(Path.home()), 'PATH': '/usr/bin:/bin'}
    if os.environ.get('ORCA_AGENT_SESSION_ID'):                    # identifica o bot que pergunta, para listar pareados
        env['ORCA_AGENT_SESSION_ID'] = os.environ['ORCA_AGENT_SESSION_ID']
    r = subprocess.run([cfg.cli, 'bot', 'list', '--json'], capture_output=True, text=True, timeout=40, env=env)
    if r.returncode:
        raise Erro(f'bot list saiu com {r.returncode}')
    dados = json.loads(r.stdout)
    bots = dados.get('result', {}).get('bots')
    if not dados.get('ok') or not isinstance(bots, list):
        raise Erro('inventário em formato inesperado')
    for b in bots:
        if not isinstance(b.get('id'), str) or not re.fullmatch(r'[A-Za-z0-9_-]{8,64}', b['id']) or 'paused' not in b:
            raise Erro('bot sem ID estável ou sem estado de pausa')
    proprio = json.loads(ler_regular(cfg.base / 'bot.json')[0])['id']
    if proprio not in [b['id'] for b in bots if not any(b.get(k) for k in REMOTO)]:
        raise Erro('o próprio bot não está no inventário: perfil errado')
    return bots, proprio, dados.get('_meta', {}).get('runtimeId'), dados['result']


def pastas(cfg):
    """ID -> pastas imediatas da raiz cujo bot.json declara esse ID."""
    mapa = {}
    with os.scandir(cfg.raiz) as itens:
        for e in itens:
            if e.is_symlink() or not e.is_dir(follow_symlinks=False):
                continue
            try:
                ident = json.loads(ler_regular(Path(e.path) / 'bot.json')[0]).get('id')
            except (OSError, ValueError, Erro, AttributeError):
                continue
            mapa.setdefault(ident, []).append(Path(e.path))
    return mapa


def soul_inicial(texto):
    partes = re.split(r'\r?\n\r?\n', texto.strip())
    linha = partes[1] if len(partes) > 1 else ''
    return partes[0] == '' or (bool(re.match(r'^# .+$', partes[0])) and len(partes) <= 2
                               and (linha == '' or bool(INICIAL.match(linha))))


def bloco_atual(cfg, proprio):
    return cfg.politica.read_text().strip().replace('{{DESTINO}}', proprio)


def classificar(bot, proprio, mapa, reg, desejado):
    """Devolve (estado, ação, detalhe, caminho). Só lê."""
    ident, r = bot['id'], reg['bots'].get(bot['id'], {})
    if ident == proprio:
        return 'excluído', None, 'é o próprio Design Engineer', None
    if r.get('excluido'):
        return 'excluído', None, r['excluido'], None
    if any(bot.get(k) for k in REMOTO):
        return 'bloqueado', None, 'bot de outro host: configurar no próprio host', None
    if bot['paused']:
        return 'excluído', None, 'pausado', None
    achados = mapa.get(ident, [])
    if len(achados) != 1:
        return 'bloqueado', None, 'pasta não encontrada' if not achados else 'ID em mais de uma pasta', None
    alvo = achados[0] / 'SOUL.md'
    try:
        texto, st = ler_regular(alvo)
    except (OSError, UnicodeDecodeError, Erro) as e:
        return 'bloqueado', None, f'SOUL.md inacessível ({type(e).__name__})', None
    if not st.st_mode & stat.S_IWUSR:
        return 'bloqueado', None, 'SOUL.md somente leitura', None
    marcas, blocos = texto.count('ORCA_UI_POLICY'), BLOCO.findall(texto)
    inst = r.get('instalado')
    if marcas == 0:
        if inst:
            return 'excluído', 'registrar_exclusao', 'o proprietário removeu o bloco', alvo
        if soul_inicial(texto):
            return 'pendente', None, 'SOUL.md ainda não configurado pelo proprietário', alvo
        return 'descoberto', 'instalar', '', alvo
    normal = blocos[0].replace('\r\n', '\n') if blocos else ''
    if marcas != 2 or len(blocos) != 1 or not inst or sha(normal) != inst['sha_bloco']:
        conhecido = r.get('conflito') == sha(texto)
        return 'em conflito', None if conhecido else 'registrar_conflito', 'bloco editado, duplicado ou de origem desconhecida', alvo
    if normal != desejado:
        return 'configurado', 'atualizar', f"da versão {inst['versao']}", alvo
    ev = r.get('evidencias', {})
    nome = 'comportamento verificado' if ev.get('comportamento') else 'comunicação testada' if ev.get('comunicacao') else 'configurado'
    return nome, None, '', alvo


def remotos(resultado):
    """Chave -> nome de cada servidor, computador e bot pareado visível agora."""
    vistos = {}
    for b in resultado['bots']:
        if any(b.get(k) for k in REMOTO):
            s = b.get('server') or {}
            vistos['servidor:' + str(s.get('on', '?'))] = s.get('name')
            vistos['bot:' + b['id']] = b.get('name')
    for c in resultado.get('clients') or []:
        vistos['computador:' + str(c.get('onClient'))] = c.get('name')
        vistos |= {'bot:' + str(b.get('id')): b.get('name') for b in c.get('bots') or []}
    return vistos


def montar(cfg):
    bots, proprio, runtime, resultado = inventario(cfg)
    reg, desejado, mapa = carregar(cfg), bloco_atual(cfg, proprio), pastas(cfg)
    linhas = []
    for b in bots:
        estado, acao, detalhe, alvo = classificar(b, proprio, mapa, reg, desejado)
        linhas.append({'id': b['id'], 'nome': b.get('name'), 'estado': estado, 'acao': acao, 'detalhe': detalhe,
                       'soul': str(alvo) if alvo else None})
    vistos = remotos(resultado)
    for chave, nome in vistos.items():
        if chave not in reg.get('remotos', []):
            linhas.append({'id': chave, 'nome': nome, 'estado': 'descoberto', 'acao': 'preparar_host',
                           'detalhe': 'pareado e ainda não tratado; a regra é gravada no próprio host', 'soul': None})
    return linhas, reg, desejado, {'runtime': runtime, 'inacessiveis': len(resultado.get('unreachable') or []),
                                   'proprio': proprio, 'remotos': sorted(vistos)}


def assinatura(linhas):
    return sha(json.dumps(sorted([l['id'], l['acao'], l['detalhe']] for l in linhas if l['acao'])))


def checar(cfg):
    cfg.estado.mkdir(mode=0o700, parents=True, exist_ok=True)
    diag = cfg.estado / 'ultima-checagem.json'
    try:
        ultima = json.loads(diag.read_text())
    except (OSError, ValueError):
        ultima = {}
    falhas, acordou = ultima.get('falhas_seguidas', 0), ultima.get('acordou')
    d = {'em': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'sessao_orca': bool(os.environ.get('ORCA_AGENT_SESSION_ID'))}
    try:
        linhas, reg, _, meta = montar(cfg)
        feito, trabalho = reg.get('relatado') or {}, [l for l in linhas if l['acao']]
        novo = trabalho and not (feito.get('assinatura') == assinatura(linhas) and time.time() - feito['em'] < REPETIR_RELATO)
        if novo and acordou and acordou['assinatura'] == assinatura(linhas) and time.time() - acordou['em'] < ESPERA_CONVERSA:
            novo = False
        elif novo:
            acordou = {'assinatura': assinatura(linhas), 'em': time.time()}
        codigo = 0 if novo else SEM_MUDANCAS
        d |= {'resultado': 'trabalho' if novo else 'sem_mudancas', 'falhas_seguidas': 0, 'bots': len(linhas),
              'acoes': [l['acao'] for l in trabalho], 'runtime': meta['runtime']}
    except Exception as e:                                         # nunca deixar o precheck cair sem diagnóstico
        falhas += 1
        codigo = 0 if falhas % CICLOS_POR_DIA == FALHAS_PARA_ACORDAR else FALHA   # acorda após 2 h e depois 1x por dia
        d |= {'resultado': 'falha', 'falhas_seguidas': falhas, 'erro': f'{type(e).__name__}: {str(e)[:200]}'}
    if acordou:
        d['acordou'] = acordou
    gravar_atomico(diag, json.dumps(d, ensure_ascii=False), 0o600)
    print(json.dumps(d, ensure_ascii=False))
    return codigo


def aplicar(cfg, so=None):
    linhas, reg, desejado, _ = montar(cfg)
    piloto = reg.get('piloto') or {}
    feitos = []
    for l in linhas:
        if not l['acao'] or l['acao'] == 'preparar_host' or (so and l['id'] != so):
            continue
        ident, r = l['id'], reg['bots'].setdefault(l['id'], {})
        r['nome'] = l['nome']
        if l['acao'] == 'registrar_exclusao':
            r['excluido'] = 'o proprietário removeu o bloco'
        elif l['acao'] == 'registrar_conflito':
            r['conflito'] = sha(ler_regular(Path(l['soul']))[0])
        elif not so and not piloto.get('validado'):
            feitos.append({'id': ident, 'resultado': 'aguarda validação do piloto'})
            continue
        else:
            alvo = Path(l['soul'])
            texto, st = ler_regular(alvo)
            fim = '\r\n' if '\r\n' in texto else '\n'
            corpo = desejado.replace('\n', fim)
            if l['acao'] == 'instalar':
                if 'ORCA_UI_POLICY' in texto:
                    raise Erro('o arquivo mudou durante a operação; nada foi gravado')
                prefixo = fim if texto.endswith(fim) else fim * 2
                novo, anterior = texto + prefixo + corpo + fim, None
                r['instalado'] = {'prefixo': prefixo, 'sufixo': fim}
            else:
                anterior = BLOCO.search(texto).group(0)
                if sha(anterior.replace('\r\n', '\n')) != r['instalado']['sha_bloco']:
                    raise Erro('o bloco mudou durante a operação; nada foi gravado')
                novo = texto.replace(anterior, corpo, 1)
            r['instalado'] |= {'versao': VERSAO, 'sha_bloco': sha(desejado), 'sha_antes': sha(texto),
                               'sha_depois': sha(novo), 'bloco_anterior': anterior, 'em': time.strftime('%Y-%m-%d %H:%M')}
            r['evidencias'] = {}
            salvar(cfg, reg)                                       # reversão registrada antes de gravar
            gravar_atomico(alvo, novo, stat.S_IMODE(st.st_mode), esperado=sha(texto))
            if ler_regular(alvo)[0] != novo:
                raise Erro('a conferência após gravar falhou')
            if not reg.get('piloto'):
                reg['piloto'] = {'id': ident, 'validado': False}
        salvar(cfg, reg)
        feitos.append({'id': ident, 'resultado': l['acao']})
    return feitos


def reverter(cfg, ident):
    reg = carregar(cfg)
    inst = reg['bots'].get(ident, {}).get('instalado')
    achados = pastas(cfg).get(ident, [])
    if not inst or len(achados) != 1:
        raise Erro('não há instalação registrada para reverter')
    alvo = achados[0] / 'SOUL.md'
    texto, st = ler_regular(alvo)
    m = BLOCO.search(texto)
    if not m or sha(m.group(0).replace('\r\n', '\n')) != inst['sha_bloco']:
        raise Erro('o bloco foi editado; reversão recusada')
    ini, fim = m.span()
    if inst.get('bloco_anterior') is None:
        if texto[:ini].endswith(inst['prefixo']):
            ini -= len(inst['prefixo'])
        if texto[fim:].startswith(inst['sufixo']):
            fim += len(inst['sufixo'])
    novo = texto[:ini] + (inst.get('bloco_anterior') or '') + texto[fim:]
    gravar_atomico(alvo, novo, stat.S_IMODE(st.st_mode), esperado=sha(texto))
    r = reg['bots'][ident]
    if inst.get('bloco_anterior'):
        anterior = inst['bloco_anterior'].replace('\r\n', '\n')
        r['instalado'] = inst | {'sha_bloco': sha(anterior), 'bloco_anterior': None,
                                 'versao': re.search(r'v([\d.]+)', anterior).group(1)}
    else:
        del r['instalado']
    r['excluido'] = 'revertido; retire a exclusão do registro para reinstalar'
    if (reg.get('piloto') or {}).get('id') == ident:
        reg['piloto'] = None
    salvar(cfg, reg)


def main(argv, cfg=None):
    cfg = cfg or Config()
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__)
        return 2
    cmd, resto = argv[0], argv[1:]
    if cmd == 'checar':
        return checar(cfg)
    try:
        if cmd == 'plano':
            linhas, reg, _, meta = montar(cfg)
            print(json.dumps({'meta': meta, 'piloto': reg.get('piloto'), 'bots': linhas}, ensure_ascii=False, indent=1))
            return 0
        with trava(cfg):
            if cmd == 'aplicar':
                so = resto[1] if resto[:1] == ['--bot'] else None
                print(json.dumps(aplicar(cfg, so), ensure_ascii=False))
            elif cmd == 'reverter':
                reverter(cfg, resto[0])
            elif cmd in ('validar', 'excluir', 'concluir'):
                if cmd == 'concluir':
                    linhas, reg, _, meta = montar(cfg)
                    reg['remotos'] = sorted(set(reg.get('remotos', [])) | set(meta['remotos']))
                    linhas = [l for l in linhas if l['acao'] != 'preparar_host']
                    reg['relatado'] = {'assinatura': assinatura(linhas), 'em': time.time()}
                else:
                    reg = carregar(cfg)
                    r = reg['bots'].setdefault(resto[0], {})
                    if cmd == 'excluir':
                        r['excluido'] = resto[1]
                    else:
                        if resto[1] not in ('comunicacao', 'comportamento') or not r.get('instalado'):
                            raise Erro('campo inválido ou bot sem bloco instalado')
                        r.setdefault('evidencias', {})[resto[1]] = f"{time.strftime('%Y-%m-%d %H:%M')} {resto[2]}"
                        if resto[1] == 'comportamento' and (reg.get('piloto') or {}).get('id') == resto[0]:
                            reg['piloto']['validado'] = True
                salvar(cfg, reg)
            else:
                print(__doc__)
                return 2
        return 0
    except (Erro, OSError, ValueError, subprocess.TimeoutExpired) as e:
        print(f'{type(e).__name__}: {e}', file=sys.stderr)
        return FALHA


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
