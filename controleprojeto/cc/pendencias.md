# Pendências do Projeto — Castles & Crusades (1ª Ed. Brasileira)

Lista viva e priorizada **apenas com o que ainda falta ser feito** no módulo **Castles & Crusades**. Todas as entregas concluídas (Etapas 01 a 97) foram movidas para o histórico em [`finalizado.md`](finalizado.md) e nos logs numerados em [`finalizado/`](finalizado/).

---

## 1. Ficha Viva na Mesa & VTT Leve (Sistema SIEGE)

- [ ] **Rolador 1-Clique do Sistema SIEGE** *(Backlog)*
  - Clicar no atributo primário ou secundário para rolar `d20 + Mod + Nível` contra CB 12 ou CB 18 automaticamente, com feedback visual de resultado.
- [ ] **Rolagens Rápidas de Ataque e Dano de Armas** *(Backlog)*
  - Clicar na arma equipada para rolar o ataque (`d20 + BpA + Mod`) e o dano com 1 toque.
- [ ] **Rastreador de PV e Recursos na Sessão** *(Backlog)*
  - Controles não-destrutivos de Pontos de Vida atuais/máximos e anotações rápidas na ficha web sem perder o estado.

---

## 2. Persistência & Fichas Editáveis

- [ ] **Salvar e Carregar Fichas (`.json` e LocalStorage)** *(Backlog)*
  - Salvar lista de personagens no navegador (`localStorage`) para troca e edição rápida.
  - Botões de "Exportar JSON" e "Importar JSON" para backup e compartilhamento de fichas.
- [ ] **Campos Interativos Preenchíveis no PDF Oficial (AcroForm)** *(Backlog)*
  - Adicionar campos de formulário PDF interativos nas caixas principais (PV atuais, itens, anotações) para quem preenche no Adobe Reader, tablet ou navegador.

---

## 3. Ferramentas para o Mestre (Castle Keeper - CK)

- **Área Dedicada do Mestre (`/cc/mestre` — Mobile-First)** *(✅ Fundação 5/5 concluída — Fase 1 iniciada)*
  - ~~Rota própria dentro do blueprint `rotas/cc.py`~~ → **Feito com blueprint isolado `rotas/cc_mestre.py`** (`/cc/mestre` e `/api/cc/mestre/ferramentas`), com acesso pelo topo de `/cc` (link opcional no card de C&C do hub ainda pendente), herdando a identidade Old School P&B / Marfim Quente e Modo Escuro.
  - **Estrutura de tela inicial (Cards tipográficos sem ícones):** *(✅ Feito na Etapa 97; 8/12 cards ativos: `nomes`, `npcs_civis`, `ambientes`, `lugares`, `masmorra`, `escudo` (`Rolador de Dados`), `oraculo` (`Reação, Moral e Oráculo`) e `salvos`; demais 4 ainda `em_breve`)* grade responsiva (2 colunas no mobile, 3–4 no desktop) com cards pequenos, sem ícones, contendo título + subtítulo curto (2–4 palavras), agrupados visualmente em **3 seções**:
    - **`IMPROVISAÇÃO`:** `Nomes`, `NPCs Civis`, `Ambientes`, `Lugares`, `Masmorra`, `Rumores & Loot`.
    - **`COMBATE & REGRAS`:** `Lacaios`, `Escudo CK` (inclui rolador de dados), `Combate`, `Consulta` (reaproveitando os 4 índices já prontos).
    - **`RITMO DE MESA`:** `Oráculo`, `Salvos`.
  - **Fluxo linear ao tocar:** *(✅ Fundação pronta na Etapa 99 — ativa automaticamente para cada card com `status: "ativo"`)* clicar em qualquer card direciona para a tela principal focada daquela ferramenta (ex.: `Nomes` → escolher `Masculino` / `Feminino` → gerar), com cabeçalho fixo (`← Voltar`), botão grande de `Sortear outro` e `Salvar` nos favoritos.
  - **Fundação (guia: [`mestre_arquitetura.md`](mestre_arquitetura.md)):**
    - [x] **Passo 1 — Isolamento limpo de arquivos** *(✅ Concluído — Etapa 97: rota, pacote, dados, template, CSS, JS, teste base e acesso no `/cc`)*
    - [x] **Passo 2 — Contrato único de resultado dos geradores + renderizador único no JS** *(✅ Concluído — Etapa 98: `contrato.py`, `GET /api/cc/mestre/contrato`, `responder_resultados()`, `resultado.js` com Copiar / Sortear outro / Salvar)*
    - [x] **Passo 3 — Navegação focada por hash (`#<id>`) com suporte ao Voltar do celular** *(✅ Concluído — Etapa 99: `navegacao.js`, telas `data-ccm-tela` automáticas para cards `ativo`, cabeçalho `sticky` com `← Voltar`, hooks `aoAbrir`/`aoFechar`)*
    - [x] **Passo 4 — `localStorage` versionado (`cc_mestre_v1`)** *(✅ Concluído — Etapa 100: `armazenamento.js` com `salvos`, `estado` por ferramenta, deduplicação, fallback em memória e integração padrão com `☆ Salvar` em `resultado.js`)*
    - [x] **Passo 5 — Testes da fundação ampliados + 1º gerador real (`Nomes`)** *(✅ Concluído — Etapa 101: `dados/cc/mestre/nomes.json`, `motor/motor_cc/mestre/nomes.py`, `GET /api/cc/mestre/nomes/opcoes`, `POST /api/cc/mestre/nomes`, `nomes.js`, card `ativo` e testes E2E)*
- [x] **Gerador de Nomes (por Raça/Cultura e Alcunha)** *(✅ Concluído — Etapa 101 em `/cc/mestre#nomes`)*
  - Banco exclusivo `dados/cc/mestre/nomes.json` com as 7 raças oficiais (Humano, Anão, Elfo, Gnomo, Halfling, Meio-Elfo, Meio-Orc), gênero e alcunhas concordadas (`masculino`, `feminino`, `neutro`), quantidade `1`/`3`/`5`, persistência de filtros e favoritos em `cc_mestre_v1`.
- [ ] **Gerador Rápido de Lacaios, NPCs e Monstros** *(Backlog)*
  - Ferramenta de 1 clique para o Mestre gerar guardas, bandidos, cultistas ou NPCs comuns com estatísticas SIEGE, armas e PV prontos para combate (além de opção para NPCs nomeados/rivais reaproveitando `procedural.py`).
- [x] **Gerador de NPCs Comuns / Civis** *(✅ Concluído — Etapa 113 em `/cc/mestre#npcs_civis`)*
  - Abas `Gerar NPC` (gênero, quantidade `1`/`3`/`5`, alcunha opcional, profissão fixada e contrato único) e `Consultar Tabelas` (134 profissões com busca e `⚡ Gerar`, 76 características físicas e 76 personalidades em 4 colunas). Classes de trabalhador e diárias adicionadas na Etapa 146. Filtro por classe adicionado na Etapa 147, frequência realista na Etapa 148, blocos `Quer ou esconde` e `Nos bolsos` na Etapa 149 e botão `Reação (1d10)` reutilizando o Oráculo na Etapa 150.
- [x] **Gerador de Ambientes, Clima e Viagem** *(✅ Concluído — Etapa 118 em `/cc/mestre#ambientes`)*
  - Aba `Gerar Ambiente` (8 biomas ou aleatório, vegetação, solo, clima/cheiro, custo por hexágono e Subhex `1d7` + Direção `1d6` opcional) e aba `Regras & Tabelas` (`Viagem & Hex`, `Biomas (8)`, `Clima (1d10)` e `Dano de Queda`).
- [ ] **Gerador de Lugares, Tavernas e Salas de Masmorra** *(Backlog)*
  - Geradores rápidos de taverna instantânea (nome, qualidade, prato/bebida, atmosfera e clientes), cidade/vila (atividade econômica, problema local, costume), lojas/estoque e salas de masmorra (função, estado, cheiro/som, destaque e pista/segredo).
- [ ] **Gerador de Rumores, Loot Menor e Relíquias** *(Backlog)*
  - Rumores de taverna/quadro de avisos com marcação secreta para o CK (`Verdadeiro`, `Meia-verdade`, `Falso/Exagero`), tesouro de bolso/bugigangas memoráveis e itens/relíquias com aparência e história curta.
- [x] **Reação, Moral e Oráculo (`Cena Completa`)** *(✅ Concluído — Etapa 125 em `/cc/mestre#oraculo`)*
  - Reação de NPC (`2d6` + Mod. CAR), Teste de Moral (`2d6` com 6 perfis e gatilhos), Oráculo Sim/Não (`1d20` com 5 probabilidades e 6 desfechos), Complicação Rápida e botão `Sortear Cena Completa` combinando ambiente + clima + encontro/NPC + reação + detalhe curioso, além da aba `Tabelas de Referência`.
- [x] **Rolador / Gerador de Dados no Escudo do Mestre (`d4`–`d100`)** *(✅ Concluído — Etapa 122 em `/cc/mestre#escudo`)*
  - Rolagem rápida 1-toque (`d4`–`d100`), quantidade, modificador, `Soma`/`Vantagem`/`Desvantagem`, histórico recente (`cc_mestre_v1`) e aba `Escudo SIEGE` com calculadora/rolador e tabelas oficiais (`introducao.json`).
- [ ] **Gerador de Encontros & Eventos Aleatórios** *(Backlog)*
  - Gerador dedicado de encontros e eventos aleatórios por contexto/local (bioma, estrada, cidade, masmorra), com integração opcional à Reação (`1d10`), Complicação e NPCs/Lacaios.
- [ ] **Rastreador de Combate** *(Backlog — `Salvos` e Notas da Sessão concluídos na Etapa 124 em `/cc/mestre#salvos`)*
  - Integração opcional com rastreador de Iniciativa/PV/Condições (`-5`/`-1`/`+1`/`+5`).