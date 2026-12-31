import fcntl, io, json, os, sys, tempfile, unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
sys.dont_write_bytecode = True
import reconciliar as R

EU, A, B = 'eu-000000', 'bot-aaaaaa', 'bot-bbbbbb'
SOUL = '# Alfa\n\nCuida do backend.\n\n## Never\n\n- Nunca faça deploy.\n'


class Caso(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        d = Path(self.t.name)
        self.raiz, self.lista = d / 'bots', d / 'lista.json'
        cli = d / 'orca'
        cli.write_text(f'#!/bin/sh\ncat {self.lista}\n')
        cli.chmod(0o755)
        self.bots, self.clientes = [], []
        self.bot(EU, 'design-engineer', '# DE\n\nDesign.\n')
        self.cfg = R.Config(self.raiz / 'design-engineer', str(cli))

    def bot(self, ident, pasta, soul=SOUL, inventario=True, **extra):
        p = self.raiz / pasta
        p.mkdir(parents=True)
        (p / 'bot.json').write_text(json.dumps({'id': ident}))
        (p / 'SOUL.md').write_bytes(soul.encode())
        if inventario:
            self.bots.append({'id': ident, 'name': pasta, 'paused': False} | extra)
            self.publicar()
        return p / 'SOUL.md'

    def publicar(self):
        self.lista.write_text(json.dumps({'ok': True, 'result': {'bots': self.bots, 'unreachable': [], 'clients': self.clientes}}))

    def run_(self, *a):
        with redirect_stdout(io.StringIO()) as o, redirect_stderr(io.StringIO()):
            c = R.main(list(a), self.cfg)
        return c, o.getvalue()

    def estado(self, ident):
        return next(l for l in json.loads(self.run_('plano')[1])['bots'] if l['id'] == ident)

    def test_sem_outros_bots_nao_ha_trabalho(self):
        self.assertEqual(self.run_('checar')[0], 10)

    def test_bot_novo_piloto_idempotencia_e_distribuicao(self):
        s = self.bot(A, 'alfa')
        s.chmod(0o640)
        b = self.bot(B, 'beta')
        self.assertEqual(self.run_('checar')[0], 0)
        self.run_('aplicar')                                   # sem piloto: não grava
        self.assertEqual(s.read_text(), SOUL)
        self.run_('aplicar', '--bot', A)
        t = s.read_text()
        self.assertTrue(t.startswith(SOUL))
        self.assertIn(f'bot:{EU}', t)
        self.assertNotIn('{{', t)
        self.assertEqual(s.stat().st_mode & 0o777, 0o640)
        self.run_('aplicar', '--bot', A)
        self.assertEqual(s.read_text(), t)
        self.run_('aplicar')                                   # piloto não validado
        self.assertEqual(b.read_text(), SOUL)
        self.run_('validar', A, 'comportamento', 'msg_x')
        self.run_('aplicar')
        self.assertIn('ORCA_UI_POLICY', b.read_text())
        self.assertEqual(self.run_('checar')[0], 10)

    def test_reversao_exata(self):
        for i, soul in enumerate([SOUL, SOUL.rstrip('\n'), SOUL.replace('\n', '\r\n')]):
            ident = f'bot-rev{i}00'
            s = self.bot(ident, f'rev{i}', soul)
            self.run_('aplicar', '--bot', ident)
            self.assertIn('ORCA_UI_POLICY', s.read_text())
            self.assertEqual(self.run_('reverter', ident)[0], 0)
            self.assertEqual(s.read_bytes(), soul.encode())
            self.assertEqual(self.estado(ident)['estado'], 'excluído')

    def test_migracao_so_do_bloco_e_reversao(self):
        s = self.bot(A, 'alfa')
        self.run_('aplicar', '--bot', A)
        v1 = s.read_text()
        s.write_text(v1 + '\n## Extra do dono\n')
        nova = Path(self.t.name) / 'politica.md'
        nova.write_text(self.cfg.politica.read_text().replace('v2.0.0', 'v2.1.0').replace('Não envie segredos.', 'Nunca envie segredos.'))
        self.cfg.politica = nova
        self.assertEqual(self.estado(A)['acao'], 'atualizar')
        self.run_('aplicar', '--bot', A)
        self.assertIn('Nunca envie segredos', s.read_text())
        self.assertTrue(s.read_text().endswith('\n## Extra do dono\n'))
        self.run_('reverter', A)
        self.assertEqual(s.read_text(), v1 + '\n## Extra do dono\n')

    def test_remocao_intencional_nao_restaura(self):
        s = self.bot(A, 'alfa')
        self.run_('aplicar', '--bot', A)
        s.write_text(SOUL)
        self.assertEqual(self.run_('checar')[0], 0)
        self.run_('aplicar')
        self.assertEqual(s.read_text(), SOUL)
        self.assertEqual(self.run_('checar')[0], 10)

    def test_bloco_editado_e_conflito(self):
        s = self.bot(A, 'alfa')
        self.run_('aplicar', '--bot', A)
        s.write_text(s.read_text().replace('Sem impacto', 'Se não houver impacto'))
        t = s.read_text()
        self.run_('aplicar')
        self.assertEqual(s.read_text(), t)
        self.assertEqual(self.estado(A)['estado'], 'em conflito')
        self.assertEqual(self.run_('checar')[0], 10)
        self.assertEqual(self.run_('reverter', A)[0], 20)

    def test_nao_elegiveis(self):
        inicial = '# Novo\n\nDescribe Novo here: what it is for, how it talks, and what it must never do.\n'
        souls = [self.bot('bot-pausado', 'p', paused=True), self.bot('bot-inicial', 'i', inicial),
                 self.bot('bot-remoto0', 'r', server={'name': 'x', 'on': 'x'}),
                 self.bot('bot-fora000', 'f', inventario=False), self.bot('bot-dupla00', 'd1')]
        self.bot('bot-dupla00', 'd2', inventario=False)
        antes = [s.read_text() for s in souls]
        self.bots.append({'id': 'bot-idoutro', 'name': 'sem pasta', 'paused': False})
        fora = Path(self.t.name) / 'fora'
        fora.mkdir()
        (fora / 'bot.json').write_text(json.dumps({'id': 'bot-link000'}))
        (fora / 'SOUL.md').write_text(SOUL)
        (self.raiz / 'link').symlink_to(fora)
        self.bots.append({'id': 'bot-link000', 'name': 'link', 'paused': False})
        alvo = self.bot('bot-soullnk', 's')
        alvo.unlink()
        alvo.symlink_to(fora / 'SOUL.md')
        self.publicar()
        self.run_('concluir')                                  # o remoto já foi relatado
        self.assertEqual(self.run_('checar')[0], 10)
        for i in ('bot-pausado', 'bot-inicial', 'bot-remoto0', 'bot-dupla00', 'bot-link000', 'bot-soullnk', 'bot-idoutro'):
            self.run_('aplicar', '--bot', i)
        self.assertEqual([s.read_text() for s in souls], antes)
        self.assertEqual((fora / 'SOUL.md').read_text(), SOUL)
        self.assertEqual(self.estado('bot-inicial')['estado'], 'pendente')

    def test_falha_de_inventario_perfil_errado_e_despertar(self):
        self.bots = [{'id': A, 'name': 'x', 'paused': False}]
        self.publicar()
        self.assertEqual(self.run_('checar')[0], 20)           # próprio bot ausente
        self.lista.write_text('não é json')
        self.assertEqual([self.run_('checar')[0] for _ in range(4)], [20, 20, 0, 20])
        self.assertEqual(self.run_('aplicar')[0], 20)

    def test_ausencia_temporaria_preserva_registro(self):
        s = self.bot(A, 'alfa')
        self.run_('aplicar', '--bot', A)
        todos, self.bots = self.bots, self.bots[:1]
        self.publicar()
        self.assertEqual(self.run_('checar')[0], 10)
        self.bots = todos
        self.publicar()
        self.assertEqual(self.run_('checar')[0], 10)
        self.assertIn('ORCA_UI_POLICY', s.read_text())

    def test_concorrencia(self):
        s = self.bot(A, 'alfa')
        self.cfg.estado.mkdir(parents=True)
        with open(self.cfg.estado / 'trava', 'w') as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            with self.assertRaises(SystemExit) as e:
                self.run_('aplicar', '--bot', A)
            self.assertEqual(e.exception.code, 30)
        with self.assertRaises(R.Erro):                        # o dono gravou no meio
            R.gravar_atomico(s, 'x', 0o600, esperado=R.sha('outra coisa'))
        self.assertEqual(s.read_text(), SOUL)
        self.assertEqual([p.name for p in s.parent.iterdir() if p.name.startswith('.ui')], [])

    def test_trabalho_relatado_nao_acorda_de_novo(self):
        self.bot(A, 'alfa')
        self.assertEqual(self.run_('checar')[0], 0)
        self.run_('concluir')
        self.assertEqual(self.run_('checar')[0], 10)
        self.bot(B, 'beta')
        self.assertEqual(self.run_('checar')[0], 0)

    def test_pareamento_acorda_uma_vez(self):
        self.clientes = [{'name': 'Mac', 'onClient': 'inst-1', 'bots': [{'id': 'bot-remoto1', 'name': 'x'}]}]
        self.publicar()
        self.assertEqual(self.run_('checar')[0], 0)
        self.assertEqual(json.loads(self.run_('aplicar')[1]), [])
        self.run_('concluir')
        self.assertEqual(self.run_('checar')[0], 10)
        salvo, self.clientes = self.clientes, []               # computador desconectou e voltou
        self.publicar()
        self.assertEqual(self.run_('checar')[0], 10)
        self.clientes = salvo
        self.publicar()
        self.assertEqual(self.run_('checar')[0], 10)
        salvo[0]['bots'].append({'id': 'bot-remoto2', 'name': 'y'})
        self.publicar()
        self.assertEqual(self.run_('checar')[0], 0)

    def test_nome_hostil_nao_vira_comando(self):
        self.bot(A, 'alfa')
        self.bots[-1]['name'] = "$(touch /tmp/ui-policy-pwn)'; rm -rf x"
        self.publicar()
        self.run_('aplicar', '--bot', A)
        self.assertFalse(os.path.exists('/tmp/ui-policy-pwn'))
        self.bots[-1]['id'] = 'x; rm'
        self.publicar()
        self.assertEqual(self.run_('checar')[0], 20)


if __name__ == '__main__':
    unittest.main()
