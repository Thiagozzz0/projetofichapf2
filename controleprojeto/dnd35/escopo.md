# Escopo do Projeto — Gerador de Fichas D&D 3.5

> Este documento é o norte oficial do módulo **Dungeons & Dragons 3.5** (`dnd35`) dentro do Portal Multi-Sistemas de Fichas RPG.

---

## 1. Visão Geral e Objetivo

Construir um **gerador procedural e montador interativo completo de fichas de personagens para D&D 3.5** utilizando **Python + Flask**, mantendo o mesmo padrão de qualidade, rigor matemático, testes automatizados e experiência de uso já consolidados nos módulos **Pathfinder 2e** (`/pf2`) e **Castles & Crusades** (`/cc`).

O sistema deve cobrir desde a **geração de Atributos e escolha de Raça/Classe nível a nível** até a **ficha completa pronta para mesa** (BBA e ataques iterativos, CA Normal/Toque/Surpreso, Testes de Resistência, Perícias com graduações e sinergias, Talentos com validação de pré-requisitos, Magias por círculo e CDs, Equipamentos/Carga e Exportação em `.txt`, `.docx` e `.pdf`).

---

## 2. Alinhamento com os Demais Sistemas (C&C e PF2e)

O D&D 3.5 posiciona-se entre os dois motores já existentes no portal:

- **O que aproveita da experiência do C&C (`/cc`):**
  - Geração clássica de atributos (`4d6` descartando o menor, `3d6`, compra por pontos / *Point Buy*, arranjo padrão).
  - **Multiclasse nível a nível** (cada nível escolhe uma classe, acumulando BBA, testes de resistência e Dados de Vida).
  - Magia Vanciana tradicional (Mago/Clérigo/Druida/Paladino/Ranger preparam por espaço; Feiticeiro/Bardo conjuram espontaneamente).
  - Estrutura clássica de combate (CA dividida em Normal, Toque e Surpreso; BBA com ataques iterativos `+6/+1`, `+11/+6/+1`; Agarrar).
- **O que aproveita da experiência do PF2e (`/pf2`):**
  - **Volume e granularidade de dados:** perícias detalhadas, árvore extensa de talentos com pré-requisitos, catálogo amplo de equipamentos e centenas de magias.
- **Pontos críticos específicos do D&D 3.5 (núcleo do motor):**
  1. **Construção nível a nível (1 a 20):** No nível 1 os pontos de perícia são multiplicados por **×4**, e a cada nível o personagem escolhe uma classe (ex.: `Guerreiro 2 / Ladino 1 / Mago 1`). Isso define o teto de graduações (`nível + 3` para perícia de classe; metade para perícia cruzada, custando 1 ou 2 pontos por graduação).
  2. **Pré-requisitos encadeados:** Talentos exigem atributo mínimo (`FOR 13`), BBA mínimo (`+1`, `+6`), outros talentos (`Ataque Poderoso -> Trespassar`) ou graduações em perícia. Devem ser modelados de forma **declarativa no JSON** desde o início.
  3. **Modificadores de Tamanho e Carga:** Raças Pequenas (Halfling, Gnomo) recebem `+1` em ataque/CA, `+4` em Furtividade, `-4` em Agarrar, capacidade de carga reduzida e dano de armas ajustado.
  4. **Falha de Magia Arcana e Penalidade de Armadura:** Armaduras afetam CA, perícias físicas e a porcentagem de falha arcana.

---

## 3. Stack Tecnológica e Estrutura de Pastas (`dnd35`)

Seguindo o isolamento multi-sistema definido em [`AGENTS.md`](../../AGENTS.md):

- **Slug único:** `dnd35` (identificador Python válido e rota limpa `/dnd35`).
- **Backend & Motor de Regras:** Python 3 + Flask (`motor/motor_dnd35/`, integrado via Blueprint em `rotas/dnd35.py` para `/dnd35` e `/api/dnd35/*`).
- **Front-End:** `templates/dnd35.html`, `static/css/dnd35/`, `static/js/dnd35/` (reaproveitando `static/js/shared/tema.js`), com design **Mobile-First** e suporte ao Modo Escuro.
- **Base de Dados em JSON (`dados/dnd35/`):** Regras, raças, tendências, divindades, classes, perícias, talentos, equipamentos e magias convertidos e validados.
- **Materiais de Referência (`ref/3.5/`):**
  - 10 PDFs base de referência:
    - `3.5 tendencias - deuses - caracteristicas.pdf`
    - `3.5 - raças básicas.pdf`
    - `3.5 - classes básico.pdf`
    - `3.5 - Perícias.pdf`
    - `3.5 - Talentos.pdf`
    - `3.5 Equipamentos.pdf`
    - `3.5 magias parte 1.pdf`, `3.5 magias 2.pdf`, `3.5 magias 3.pdf`, `3.5 magias 4.pdf`
- **Scripts de Extração e Validação (`scripts/dnd35/`):** Scripts Python de conversão e validação cruzada dos JSONs em `dados/dnd35/`.
- **Testes (`tests/dnd35/`):** Suíte automatizada em `unittest` (`.venv\Scripts\python.exe -m unittest discover tests`).
- **Governança (`controleprojeto/dnd35/`):** `escopo.md`, `pendencias.md`, `finalizado.md`, logs sequenciais em `finalizado/` e propostas futuras em `sugestoes/`.

---

## 4. Fases Macro de Execução (Roteiro Recomendado)

| Fase | Descrição | Estratégia |
| :--- | :--- | :--- |
| **Fase 0** | Escopo, Governança e Identidade Visual | Definir escopo do MVP (11 classes básicas e 7 raças do *Livro do Jogador*, níveis 1–20; Classes de Prestígio na Fase 2), métodos de atributo e estética da ficha `/dnd35` (ex.: pergaminho clássico anos 2000 estilo PHB 3.5, mobile-first). |
| **Fase 1** | Conversão dos PDFs de `ref/3.5/` para `dados/dnd35/` | Extrair do **menor para o maior**: 1) Tendências/Deuses/Características + Raças; 2) Perícias; 3) Classes básicas; 4) Talentos (pré-requisitos declarativos em JSON); 5) Equipamentos; 6) Magias (partes 1–4 por último para não travar o motor). |
| **Fase 2** | Motor de Regras (`motor/motor_dnd35/`) guiado por Testes (`tests/dnd35/`) | Construir e validar em Python puro: atributos + bônus raciais e aumentos de nível (`4/8/12/16/20`), progressão multiclasse nível a nível, validador de perícias (`nível+3`, cruzadas, sinergia `+2`), validador de pré-requisitos de talentos, combate (CA normal/toque/surpreso, ataques, agarrar, carga) e magia (slots, bônus por atributo, CDs, falha arcana). |
| **Fase 3** | Rotas (`/dnd35`), Interface Web e Gerador Procedural | Criar Blueprint `rotas/dnd35.py`, card no `templates/hub.html`, montador passo a passo + gerador procedural em `templates/dnd35.html`. |
| **Fase 4** | Exportadores (`.txt`, `.docx` e `.pdf`) | Geração de fichas prontas para mesa com o mesmo padrão de qualidade e travas dos módulos existentes. |
| **Fase 5** | Suíte Integrada, Casos de Borda e Expansões | Cobertura completa de testes integrados, revisão visual mobile/desktop e eventual suporte a Classes de Prestígio/suplementos. |

---

## 5. Regras Operacionais e Versionamento Git Automático

- **Isolamento Multi-Sistema:** Alterações no módulo `dnd35` nunca devem quebrar rotas, testes ou estilos de `/pf2` ou `/cc`.
- **Ambiente Python:** Executar sempre via `.venv\Scripts\python.exe -m unittest discover tests`.
- **Regra Obrigatória de Commit e Push Automáticos (espelhada em `AGENTS.md`):**
  > Sempre que qualquer tarefa ou alteração for concluída e testada/validada no projeto, **sem perguntar antes**, deve-se executar em sequência:
  > 1. `git status --short` (garantindo que arquivos ignorados/PDFs fonte não estejam expostos).
  > 2. `git add .`
  > 3. `git commit -m "<mensagem clara em pt-BR alinhada exatamente com o que foi feito>"`
  > 4. `git push` para sincronizar imediatamente com `origin/main`.
