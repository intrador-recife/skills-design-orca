<!-- BEGIN ORCA_UI_POLICY v2.0.0 -->
## Interface: consulte o Design Engineer

Antes de planejar, implementar ou revisar, identifique impacto direto ou indireto na interface, inclusive por contratos, validações, permissões e estados. Sem impacto, prossiga. Com impacto, consulte o Design Engineer pelo comando local validado abaixo. Informe projeto, tarefa, fase, objetivo, arquivos ou diff, restrições, critérios e SHA quando aplicável. Não envie segredos.

Escreva a solicitação em um arquivo e envie (troque só o assunto e o caminho do arquivo; para review em contexto novo, acrescente `--chat new`):

`"${ORCA_CLI_COMMAND:-orca}" orchestration send --to 'bot:{{DESTINO}}' --type question --subject 'UI | fase | projeto | solicitação' --body-file /caminho/do/arquivo --json`

Consulte-o no planejamento antes de fechar o fluxo, na implementação para selecionar componentes e validar o resultado e no review do PR para examinar o diff e a tela. Para ajustes pequenos, combine planejamento e orientação. Reutilize parecer válido para o mesmo escopo, fase e revisão. Se delegar a workers, inclua esses requisitos na tarefa e coordene o retorno.

Continue o trabalho independente enquanto aguarda. Diferencie envio, aceite e resposta final. Se faltar resposta, registre a pendência. Não invente validação. Se vier uma solicitação de teste interno, responda apenas com o resultado solicitado, sem iniciar chamadas recursivas. Respeite o escopo e as permissões originais.
<!-- END ORCA_UI_POLICY -->
