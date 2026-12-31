# Instruções Permanentes do Projeto — Portal de Fichas RPG

Este arquivo é carregado automaticamente em toda execução no workspace. Siga estas regras em todas as tarefas:

## 1. Versionamento Git (Manual)

- **Não** execute `git add`, `git commit` ou `git push` automaticamente ao finalizar tarefas — o versionamento é feito manualmente pelo usuário.
- Apenas execute comandos Git de escrita quando o usuário pedir explicitamente.

## 2. Isolamento Multi-Sistema (PF2e, Castles & Crusades e D&D 3.5)

- **Compartilhados:** `app.py`, `rotas/comum.py`, `rotas/hub.py`, `templates/hub.html`, `static/css/hub.css`, `static/js/shared/tema.js`.
- **Pathfinder 2e (`/pf2`):** `rotas/pf2.py`, `dados/pf2/`, `motor/motor_pf2/`, `templates/pf2.html`, `static/css/pf2/*.css`, `static/js/pf2/*.js`, `scripts/pf2/`, `tests/pf2/`.
- **Castles & Crusades (`/cc`):** `rotas/cc.py`, `dados/cc/`, `motor/motor_cc/`, `templates/cc.html`, `static/css/cc/*.css`, `static/js/cc/*.js`, `scripts/cc/`, `tests/cc/`.
- **Dungeons & Dragons 3.5 (`/dnd35`):** `rotas/dnd35.py`, `dados/dnd35/`, `motor/motor_dnd35/`, `templates/dnd35.html`, `static/css/dnd35/*.css`, `static/js/dnd35/*.js`, `scripts/dnd35/`, `tests/dnd35/`.
- Alterações em um sistema **nunca** devem quebrar rotas, testes ou estilos dos outros. Sempre rode os testes relevantes após edições compartilhadas (`app.py`, `rotas/`, `templates/hub.html`, `static/js/shared/tema.js`, etc.).

## 3. Diretrizes de Castles & Crusades (1ª Ed. Brasileira)

- **Atributos:** Suportar os 4 métodos na criação (`Old School: 3d6 em ordem`, `Clássico: 3d6`, `Heróico: 4d6` e `Distribuído: 62 pontos`), sempre estampando o método escolhido no cabeçalho da ficha (Web, `.txt`, `.docx` e `.pdf`).
- **Identidade Visual e Mobile-First (`/cc`):** Manter estética **Old School / AD&D Preto & Branco Clássico de Livro** (papel off-white, tinta nanquim preta, faixas sólidas em `Cinzel`, molduras duplas retas, tipografia serifada e suporte ao Modo Escuro em carvão/creme) e ergonomia para jogadores de **celular** (alvos de toque `>= 44px`, `font-size: 16px` em inputs mobile, tabelas responsivas e passo inicial enxuto).

## 4. Diretrizes de Dungeons & Dragons 3.5 (Livro do Jogador)

- **Atributos e Bônus Tipados:** Suportar os 9 métodos oficiais de `dados/dnd35/atributos.json` (estampando o método escolhido na ficha Web, `.txt`, `.docx` e `.pdf`) e aplicar `AcumuladorBonus` (`motor/motor_dnd35/bonus.py`) para regras oficiais de empilhamento.
- **Identidade Visual e Marcos (`/dnd35`):** Manter estética **Pergaminho Clássico PHB 3.5 + Carmesim + Ouro Antigo** (mobile-first com alvos de toque `>= 44px`, `font-size: 16px` no mobile e Modo Escuro), seguindo a evolução incremental por marcos (`Nível 1 → 5 → 10 → 15 → 20`).

## 5. Governança e Ambiente Python

- Registre cada entrega concluída em `controleprojeto/<sistema>/finalizado/` (`XX.md` sequencial com **data e hora**, resumo e arquivos afetados) e mantenha `finalizado.md` e `pendencias.md` atualizados.
- Execute Python e testes pelo ambiente virtual do projeto (`.venv\Scripts\python.exe -m unittest ...`) ou pelo interpretador Python 3 configurado no sistema (`python -m unittest ...`).
- **Execução de testes sem travar em segundo plano (Windows):** a suíte completa (`python -m unittest discover tests`) leva ~2,5 minutos (devido à geração de PDFs) e pode ir para segundo plano sem notificar automaticamente ao terminar. Por isso:
  - Priorize primeiro os **testes focados** do módulo alterado (ex.: `python -m unittest tests.cc.test_cc_mestre`), que rodam em poucos segundos e não vão para segundo plano.
  - Quando precisar rodar a suíte completa (`discover tests`), configure `NotificationTimeoutSeconds` (ex.: `180`) no `run_command` para evitar ficar parado pela metade esperando retorno.
