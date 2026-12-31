# `dados/cc/mestre/` — Tabelas da Área do Mestre (Castle Keeper)

Pasta **exclusiva** da Área do Mestre de Castles & Crusades (`/cc/mestre`). Nada aqui é lido pelo gerador de fichas do jogador (`/cc`), e os JSONs do jogador (`dados/cc/*.json`) **não** devem ser alterados para atender ao Mestre — apenas lidos, quando fizer sentido reaproveitar (ex.: `nomes_titulos.json` e o banco compartilhado `dados/cc/nomes.json`).

## Arquivos

| Arquivo | Função |
| :--- | :--- |
| `ferramentas.json` | Registro único dos cards (seções, ordem, título, subtítulo e status `em_breve` / `ativo`). |
| `senha.json` | PIN de 4 números para acesso ao Escudo do Mestre (`/cc/mestre`). Editável diretamente para troca rápida (leitura sem cache). |
| `masmorra.json` | 40 tabelas aleatórias completas de geração e preenchimento de masmorras, convertidas de `ref/cc/Gerador Masmorra.pdf` (pp. 291–302). |
| `npcs_civis.json` | 134 profissões medievais (Tabela 60) com `classe` de trabalhador (7 classes com valores médios, `peso` de sorteio e `bolso_moedas` em `classes_trabalho`, criação própria do projeto; `valor` na profissão substitui o da classe), 76 características físicas (Tabela 4.3), 76 personalidades (Tabela 4.2), 40 `ganchos` ("Quer ou esconde") e 40 `objetos_bolso` ("Nos bolsos"), convertidas de `ref/cc/NPCS.xlsx`. |
| `ambientes.json` | 8 biomas (vegetação e solo `1d10`), clima e cheiros (`1d10`), viagem por hexágono, regras rápidas, dano de queda e diagrama de subhex, convertidos de `ref/cc/Regras Hex.xlsx`. |
| `lugares.json` | Banco extensível de estabelecimentos e construções em `estabelecimentos.<id>` (hoje ativo: `estalagens`, com Tabela I `1d4` + Tabela II `d120` de 4 colunas × 120 itens; preparado para `lojas`, `ferrarias`, `templos`, `guildas` e `construcoes`). |
| `oraculo.json` | Tabelas de Reação inicial (`2d6`), Moral (`2d6` com 6 perfis, gatilhos e reações de falha), Oráculo Sim/Não (`1d20` em 5 probabilidades e 6 desfechos), 30 complicações rápidas e 30 detalhes curiosos para `Cena Completa`. |

> **Compartilhado com `/cc`:** `nomes.json` foi promovido para `dados/cc/nomes.json` para centralizar o banco aleatório de nomes e alcunhas neutras entre o Gerador de Fichas do Jogador (`/cc`) e a Área do Mestre (`/cc/mestre`).

## Convenções para os próximos JSONs

- **1 gerador = 1 arquivo** (ex.: `npcs_civis.json`, `ambientes.json`, `lugares.json`, `masmorra.json`, `rumores_loot.json`, `oraculo.json`, `lacaios.json`).
- Todo arquivo começa com `"versao": 1` e `"descricao"`.
- Chaves e IDs em `snake_case` sem acento; textos exibidos em português com acento.
- Tabelas são **listas simples de strings** sempre que possível (fácil de expandir sem mexer em código).
- Ao ativar uma ferramenta, trocar seu `status` para `"ativo"` em `ferramentas.json`.
