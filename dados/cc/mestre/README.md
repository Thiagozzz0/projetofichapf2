# `dados/cc/mestre/` — Tabelas da Área do Mestre (Castle Keeper)

Pasta **exclusiva** da Área do Mestre de Castles & Crusades (`/cc/mestre`). Nada aqui é lido pelo gerador de fichas do jogador (`/cc`), e os JSONs do jogador (`dados/cc/*.json`) **não** devem ser alterados para atender ao Mestre — apenas lidos, quando fizer sentido reaproveitar (ex.: `nomes_titulos.json`).

## Arquivos

| Arquivo | Função |
| :--- | :--- |
| `ferramentas.json` | Registro único dos cards (seções, ordem, título, subtítulo e status `em_breve` / `ativo`). |
| `nomes.json` | Banco de nomes, sobrenomes/clãs e alcunhas para as 7 raças oficiais de C&C, ampliado com `ref/cc/Nomes.pdf`. |

## Convenções para os próximos JSONs

- **1 gerador = 1 arquivo** (ex.: `npcs_civis.json`, `ambientes.json`, `lugares.json`, `masmorra.json`, `rumores_loot.json`, `oraculo.json`, `lacaios.json`).
- Todo arquivo começa com `"versao": 1` e `"descricao"`.
- Chaves e IDs em `snake_case` sem acento; textos exibidos em português com acento.
- Tabelas são **listas simples de strings** sempre que possível (fácil de expandir sem mexer em código).
- Ao ativar uma ferramenta, trocar seu `status` para `"ativo"` em `ferramentas.json`.
