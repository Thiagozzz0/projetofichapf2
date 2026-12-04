# Histórico de Tarefas Finalizadas — D&D 3.5

Este arquivo funciona como índice mestre de tudo que já foi finalizado no módulo **Dungeons & Dragons 3.5** (`/dnd35`).

> **Regra de Registro:** Sempre que uma alteração, extração ou etapa do módulo D&D 3.5 for concluída, deve ser criado um novo arquivo Markdown numerado sequencialmente dentro de [`finalizado/`](finalizado/) (`01.md`, `02.md`, ...) contendo obrigatoriamente **data e hora**, o resumo do que foi feito e os arquivos afetados.

---

## Registros Numerados

| Etapa | Data e Hora | Resumo | Arquivo |
| :--- | :--- | :--- | :--- |
| **01** | `02/12/2026 — 22:47` | Criação da governança inicial do módulo **D&D 3.5** em `controleprojeto/dnd35/` (`escopo.md` com o plano de arquitetura e roteiro por fases, `pendencias.md`, `finalizado.md`, `finalizado/01.md` e `sugestoes/README.md`) e inclusão no índice `controleprojeto/README.md` | [01.md](finalizado/01.md) |
| **02** | `03/12/2026 — 09:21` | Extração e geração de `dados/dnd35/classes.json` via `scripts/dnd35/gerar_classes_json.py` com as 11 classes básicas (níveis 1–20), magias/dia e conhecidas, regras de multiclasse, familiares, companheiro animal e montaria especial | [02.md](finalizado/02.md) |
| **03** | `03/12/2026 — 10:58` | Extração e geração de `dados/dnd35/racas.json` via `scripts/dnd35/gerar_racas_json.py` com as 7 raças básicas (ajustes, tamanho, deslocamento, bônus raciais, idiomas, nomes e traços) | [03.md](finalizado/03.md) |
| **04** | `03/12/2026 — 11:06` | Extração e geração de `dados/dnd35/pericias.json` via `scripts/dnd35/gerar_pericias_json.py` com as 45 entradas de perícias, 29 sinergias declarativas, 20 idiomas e cruzamento com `classes.json` | [04.md](finalizado/04.md) |
| **05** | `03/12/2026 — 13:38` | Extração e geração de `dados/dnd35/talentos.json` via `scripts/dnd35/gerar_talentos_json.py` com os 109 talentos (92 gerais, 8 criação de item, 9 metamágicos) e pré-requisitos declarativos validados contra `classes.json` e `pericias.json` | [05.md](finalizado/05.md) |
| **06** | `03/12/2026 — 14:24` | Extração e geração de `dados/dnd35/equipamentos.json` via `scripts/dnd35/gerar_equipamentos_json.py` cobrindo Capítulo 7 (Tabelas 7–1 a 7–8): 76 armas/munições, 12 armaduras, 6 escudos, 3 acessórios e 170 itens/serviços em 8 categorias | [06.md](finalizado/06.md) |
| **07** | `03/12/2026 — 14:35` | Extração e geração de `dados/dnd35/descricao.json` via `scripts/dnd35/gerar_descricao_json.py` cobrindo Capítulo 6 (9 tendências, 19 deuses, Tabelas 6–1 a 6–6 de raças, classes, idade, envelhecimento, altura e peso) | [07.md](finalizado/07.md) |
| **08** | `03/12/2026 — 15:23` | Extração inicial de `dados/dnd35/magias.json` (Parte 1) via `scripts/dnd35/gerar_magias_json.py`: 1.017 entradas nas listas das 6 classes conjuradoras, 22 domínios de clérigo validados contra `descricao.json` e 42 descrições completas (pp. 197–205) | [08.md](finalizado/08.md) |
| **09** | `03/12/2026 — 15:45` | Integração contínua da Parte 2 (`ref/3.5/3.5 magias 2.pdf`, pp. 206–235) em `dados/dnd35/magias.json` totalizando 217 magias detalhadas (Abençoar Água até Escrita Ilusória), com recomposição sem quebras de `Armadilha` entre pp. 205–206 | [09.md](finalizado/09.md) |
| **10** | `03/12/2026 — 16:35` | Integração contínua da Parte 3 (`ref/3.5/3.5 magias 3.pdf`, pp. 236–265) em `dados/dnd35/magias.json` totalizando 398 magias detalhadas (Abençoar Água até Névoa Mortal), com recomposição sem quebras de `Escrita Ilusória` entre pp. 235–236 | [10.md](finalizado/10.md) |
| **11** | `03/12/2026 — 17:00` | Conclusão da extração de `dados/dnd35/magias.json` com a Parte 4 (`ref/3.5/3.5 magias 4.pdf`, pp. 266–303): 601 magias detalhadas (Abençoar Água até Zona da Verdade), 1.017 entradas por classe, 22 domínios e fechamento completo da Fase 1 | [11.md](finalizado/11.md) |
| **12** | `03/12/2026 — 17:41` | Mapeamento vetorial de `dados/dnd35/estrutura_ficha.json` via `scripts/dnd35/gerar_estrutura_ficha_json.py` e cópia do template oficial em branco `dados/dnd35/templates/ficha_oficial_dnd35.pdf` (2 páginas A4 sem AcroForm: perícias, ataques, equipamentos, talentos, idiomas e magias) | [12.md](finalizado/12.md) |
| **13** | `04/12/2026 — 07:55` | Extração e geração de `dados/dnd35/atributos.json` via `scripts/dnd35/gerar_atributos_json.py` cobrindo os 9 métodos oficiais de geração de atributos (padrão, compra por pontos 15/22/25/28/32, Valores de Elite, Jogada Flutuante, Orgânicos, Padrão Personalizados/Aleatórios e Poderosos) | [13.md](finalizado/13.md) |
| **14** | `04/12/2026 — 08:56` | Conclusão da **Fase 0 — Esqueleto, Camada de Dados e Blueprint** de D&D 3.5: criação de `motor/motor_dnd35/` (`dados.py` + `__init__.py`), Blueprint `rotas/dnd35.py` (`/dnd35`, `/dnd-3-5`, `/api/dnd35/status`), integração em `/api/saude` e card `#card-sistema-dnd35` no Hub, página inicial PHB 3.5 mobile-first (`templates/dnd35.html`, `static/css/dnd35/dnd35.css`, `static/js/dnd35/dnd35.js`) e testes em `tests/dnd35/` (89/89 testes aprovados) | [14.md](finalizado/14.md) |
