# Revisão automática de PRs

Configure a automação apenas nos repositórios para os quais há autorização. Use o identificador OWNER/REPO, o número do PR e o caminho da skill na instalação local.

1. Consulte o HEAD e os checks pelo GitHub. Se o SHA mudou, avalie o novo delta.
2. Deduplique por repositório, PR, fase e SHA. Use os scripts da pasta scripts conforme o ambiente.
3. Leia requisitos do projeto, diff, comentários, conversas de linha e revisões. Reproduza os caminhos alterados com dados fictícios e aponte as lacunas.
4. Vincule o parecer às evidências do mesmo SHA. Comente no PR somente quando autorizado.
5. Se o ambiente usar Orca, consulte o guia de automações instalado antes de configurar uma espera. Confira a identidade e o destino da publicação.
