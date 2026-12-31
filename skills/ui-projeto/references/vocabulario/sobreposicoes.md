# Sobreposições

Nunca peça "popup": escolha pelo que a pessoa vai fazer.

| Termo | Quando | Cuidado |
| --- | --- | --- |
| Drawer | ver detalhes sem sair da página | foco entra, Esc fecha, foco volta à origem |
| Bottom sheet | o mesmo, no celular | botão de fechar além do gesto de arrastar |
| Popover | painel pequeno junto do botão, com controles | fecha com clique fora e Esc; não sai da tela a 320px |
| Tooltip | poucas palavras sobre um ícone ou botão | aparece também no foco; nada essencial, pois não há hover no toque |
| Toast | confirmar algo que deu certo, com Desfazer se couber | erro, recusa ou algo a resolver fica fixo junto da ação; anuncie com `aria-live` |
| Banner | aviso que vale para a página toda e permanece | um por vez, com a ação que resolve |

Decisão que precisa interromper, como excluir, é modal: diz o que será afetado e se dá para desfazer.
