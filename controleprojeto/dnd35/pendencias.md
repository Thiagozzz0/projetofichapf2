# Pendências do Projeto — D&D 3.5

Lista viva e priorizada com o que falta ser planejado e implementado no módulo **Dungeons & Dragons 3.5** (`/dnd35`). As entregas concluídas são registradas em [`finalizado.md`](finalizado.md) e nos logs numerados em [`finalizado/`](finalizado/).

---

## Fase 0 — Definição de Escopo, Identidade e Esqueleto

- [x] **Fechar decisões de MVP do D&D 3.5**
  - Estratégia incremental por marcos de nível: **Nível 1** (ponta a ponta: motor + web + exportação e ajustes) → **Nível 5** → **Nível 10** → **Nível 15** → **Nível 20**.
  - Confirmar escopo inicial: 11 classes básicas e 7 raças do *Livro do Jogador*, deixando Classes de Prestígio para fase posterior.
  - Definir métodos de geração de atributos suportados (ex.: Arranjo Padrão `15/14/13/12/10/8`, *Point Buy*, `4d6` descartando o menor, `3d6` — todos os 9 métodos extraídos em `dados/dnd35/atributos.json`).
  - Definir paleta e identidade visual da ficha `/dnd35` (pergaminho clássico estilo PHB 3.5 + carmesim + ouro antigo, mobile-first com modo escuro).
  - Fluxo híbrido da ficha: 2 caminhos na entrada (**Criar Ficha Manual** vs. **Gerar Procedural**) + botões de **"Gerar / Sugerir" por etapa** dentro do modo Manual (atributos, perícias, talentos, magias, equipamento), reutilizando o mesmo motor de validação.
- [x] **Criar estrutura inicial de pastas e Blueprint**
  - `dados/dnd35/`, `motor/motor_dnd35/`, `scripts/dnd35/`, `static/css/dnd35/`, `static/js/dnd35/`, `tests/dnd35/`, `rotas/dnd35.py`, `templates/dnd35.html` e card no `templates/hub.html` (`rotas/hub.py` e `rotas/__init__.py` integrados, sem regressões).

---

## Fase 1 — Extração e Validação de Dados (`ref/3.5/` → `dados/dnd35/`)

Ordem planejada do menor para o maior volume:

- [x] **Tendências, Deuses e Características** (`ref/3.5/3.5 tendencias - deuses - caracteristicas.pdf`) — `dados/dnd35/descricao.json` gerado via `scripts/dnd35/gerar_descricao_json.py` (9 tendências, Tabela 6–1, 19 deuses, Tabelas 6–2 e 6–3, idade inicial, envelhecimento e altura/peso para as 7 raças) e validado contra `racas.json`, `classes.json` e `equipamentos.json`
- [x] **Raças Básicas** (`ref/3.5/3.5 - raças básicas.pdf`) (`dados/dnd35/racas.json`)
- [x] **Perícias** (`ref/3.5/3.5 - Perícias.pdf`) — atributo-chave, treinada/destreinada, penalidade de armadura e sinergias (`+2` com 5+ graduações) (`dados/dnd35/pericias.json`)
- [x] **Classes Básicas** (`ref/3.5/3.5 - classes básico.pdf`) — BBA, Fort/Ref/Von, DV, perícias/nível, perícias de classe, proficiências, magias/dia e habilidades (`dados/dnd35/classes.json`)
- [x] **Talentos** (`ref/3.5/3.5 - Talentos.pdf`) — pré-requisitos estruturados declarativamente em JSON (`bba_min`, `atributos_min`, `talentos_req`, `pericias_req`) (`dados/dnd35/talentos.json`)
- [x] **Equipamentos** (`ref/3.5/3.5 Equipamentos.pdf`) — `dados/dnd35/equipamentos.json` gerado via `scripts/dnd35/gerar_equipamentos_json.py` (76 armas/munições, 12 armaduras, 6 escudos, 3 acessórios, 170 itens/serviços em 8 categorias e regras/tabelas 7-1 a 7-8) e validado contra `classes.json` e `pericias.json`
- [x] **Magias** (`ref/3.5/3.5 magias parte 1.pdf`, `3.5 magias 2.pdf`, `3.5 magias 3.pdf`, `3.5 magias 4.pdf`) — **Capítulo 11 completo (Partes 1–4)** em `dados/dnd35/magias.json` via `scripts/dnd35/gerar_magias_json.py` (1.017 entradas nas listas por classe, 22 domínios de clérigo e 601 descrições contínuas pp. 197–303 sem quebras entre partes, de `Abençoar Água` até `Zona da Verdade`) — **Fase 1 concluída!**
- [x] **Estrutura Oficial da Ficha PDF** (`ref/3.5/3.5 ficha.pdf`) — `dados/dnd35/estrutura_ficha.json` gerado via `scripts/dnd35/gerar_estrutura_ficha_json.py` e template em branco salvo em `dados/dnd35/templates/ficha_oficial_dnd35.pdf` (2 páginas A4 mapeadas por coordenadas vetoriais: 55 linhas de perícias, 6 blocos de ataque, 48 itens, 14 talentos, 31 habilidades, 6 idiomas e 10 círculos de magia)
- [x] **Estilos de Rolagem e Compra de Atributos** (`ref/3.5/Estilos de Rolagens de Atributos.pdf`) — `dados/dnd35/atributos.json` gerado via `scripts/dnd35/gerar_atributos_json.py` (9 métodos oficiais: padrão `4d6` descarta menor, compra por pontos `15/22/25/28/32`, Valores de Elite, Jogada Flutuante, Orgânicos, Padrão Personalizados/Aleatórios e Poderosos)

---

## Fase 2 — Motor de Regras (`motor/motor_dnd35/`) + Testes (`tests/dnd35/`)

- **Diretriz de Arquitetura (Obrigatória desde o Nível 1): Resolvedor de Bônus Tipados / Empilhamento** — documentada em [`arquitetura_motor.md`](arquitetura_motor.md) e implementada em `motor/motor_dnd35/bonus.py`
  - Acumulador modular de modificadores `{valor, tipo, fonte}` aplicado a todas as fórmulas.
  - Regra oficial 3.5: bônus do mesmo `tipo` (armadura, escudo, melhoria, moral, sorte, deflexão, natural, competência, sagrado/profano, etc.) **não se acumulam** (prevalece o maior); `esquiva`, `circunstancia` (fontes distintas), `sem_tipo`, `racial`, `sinergia` e penalidades acumulam conforme regra.
  - Rastreabilidade preservada (`ativos`, `sobrepostos`, `condicionais`) para auditoria e exibição na ficha.

- [x] **Marco Nível 1 (Base completa e validada)**
  - [x] **Resolvedor de Bônus Tipados + Atributos e Modificadores** (`motor/motor_dnd35/bonus.py` e `motor/motor_dnd35/atributos.py` — 9 métodos oficiais, Point Buy, sugestões procedurais, bônus raciais, piso de Inteligência 3, aumentos `4/8/12/16/20` e 10 novos testes em `tests/dnd35/`)
  - [x] **Raças e Classe inicial no 1º nível** (`motor/motor_dnd35/racas.py` e `motor/motor_dnd35/classes.py` — traços das 7 raças, DV cheio + `mod_con`, BBA, Fort/Ref/Von via `AcumuladorBonus`, proficiências, habilidades de classe, validação de tendência, ouro inicial nos 3 modos e pontos de perícia `×4` com 6 novos testes em `tests/dnd35/`)
  - [x] **Validador de Perícias (sem sinergias)** (`motor/motor_dnd35/pericias.py` — expansão `conhecimento_todos`, classe vs. cruzada, teto `4` / `2`, meia-graduação, `falar_idioma`, `somente_treinado`, penalidade de armadura `1x`/`2x`, bônus raciais via `AcumuladorBonus` e 5 novos testes em `tests/dnd35/`)
  - [x] **Validador de Talentos** (`motor/motor_dnd35/talentos.py` — slots de 1º nível, bônus Humano/Guerreiro/Monge/Mago/Ranger, checagem completa de pré-requisitos, extração de modificadores tipados, sugestor procedural por classe e 5 novos testes em `tests/dnd35/`)
  - [x] **Combate e Carga** (`motor/motor_dnd35/equipamentos.py` e `motor/motor_dnd35/combate.py` — Tabela 9-1 de carga em kg com fator de tamanho, deslocamento Anão/Bárbaro, pior penalidade equipamento vs. carga, falha arcana, CA Normal/Toque/Surpreso com Sabedoria do Monge, Iniciativa, Agarrar, Ataques 1M/2M/Acuidade/Distância e 5 novos testes em `tests/dnd35/`)
  - [x] **Sistema de Magia nível 0 e 1** (`motor/motor_dnd35/magias.py` — atributo mínimo `10 + círculo` bloqueando espaços e magias conhecidas, bônus por atributo alto, CD `10 + círculo + mod`, falha de magia arcana com exceção de armadura leve do Bardo, domínios de Clérigo e 4 novos testes em `tests/dnd35/`)
  - [x] **Gerador Procedural de Nível 1** (`motor/motor_dnd35/procedural.py` — orquestrador Manual/Híbrido `gerar_ficha_dnd35_nivel_1` + gerador determinístico `gerar_personagem_procedural_dnd35` para todas as 11 classes e 7 raças com 3 novos testes em `tests/dnd35/`)
- [x] **Marco Nível 5 — Progressão Single-Class (Níveis 1 a 5)** (3 regras de PV `dado_cheio`/`rolar`/`rolar_2x_maior` no 1º nível e rolagem 1x nos níveis 2+, aumento `+1` no 4º nível, talento geral no 3º + talentos bônus/automáticos até o 5º, 29 sinergias de perícias `5+ graduações`, habilidades acumuladas e bônus de classe, magias até 3º círculo, Web `/dnd35` + Exportadores `.txt`/`.docx`/`.pdf`)
- [ ] **Multiclasse básica** (composição de classes nível 2–5+, soma de DVs/BBA/TR por classe e controle de perícia de classe cruzada)
- [ ] **Marco Nível 10** (progressão 6–10, ataques iterativos, aumento no 8º, talentos 6/9, magias até 5º círculo)
- [ ] **Marco Nível 15** (progressão 11–15, aumento no 12º, talentos 12/15, magias até 8º círculo)
- [ ] **Marco Nível 20** (progressão 16–20, aumentos 16/20, talento 18, magias até 9º círculo)

---

## Fase 3 — Interface Web (`/dnd35`) e API (`/api/dnd35/*`) — Níveis 1 a 5

- [x] **Rotas API e página `/dnd35`** (`rotas/dnd35.py` — `/api/dnd35/opcoes`, `/magias`, `/rolar-atributos`, `/sugerir-atributos`, `/sugerir-etapa`, `/gerar`, `/procedural` e `/exportar/{txt,docx,pdf}`)
- [x] **Montador interativo + Gerador procedural + Ficha pronta mobile-first** (`templates/dnd35.html`, `static/css/dnd35/dnd35.css`, `static/js/dnd35/render_ficha.js`, `static/js/dnd35/dnd35.js`)

---

## Fase 4 — Exportação de Fichas — Níveis 1 a 5

- [x] **Exportadores `.txt`, `.docx` e `.pdf`** em `motor/motor_dnd35/exportacao/` (`comum.py`, `exportar_txt.py`, `exportar_docx.py`, `exportar_pdf.py`, validados em `tests/dnd35/test_dnd35_api_exportacao.py` e `tests/dnd35/test_dnd35_nivel_5.py`)
