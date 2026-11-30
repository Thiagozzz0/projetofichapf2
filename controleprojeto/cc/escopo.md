# Escopo do Projeto — Gerador de Fichas Castles & Crusades (1ª Edição Brasileira)

> Este documento é o norte oficial do módulo **Castles & Crusades** (C&C — 1ª Edição Brasileira com erratas vigentes) dentro do Portal de Fichas RPG.

---

## 1. Visão Geral e Objetivo

Construir um **gerador procedural e montador interativo completo de fichas de personagens para Castles & Crusades (1ª Edição Brasileira)** utilizando **Python + Flask**, seguindo o mesmo padrão de qualidade, rigor matemático e experiência de uso adotado no módulo Pathfinder 2e.

O sistema deve cobrir desde a **definição de Atributos (Primários e Secundários — Sistema SIEGE)** até os **detalhes finais da ficha pronta para mesa** (Classe de Armadura, Pontos de Vida, Bônus de Ataque Base, Habilidades de Raça e Classe, Magias por Círculo, Equipamentos, Carga/Peso, Dinheiro restante e Exportação).

---

## 2. Stack Tecnológica e Estrutura de Pastas (C&C)

- **Backend & Motor de Regras:** Python 3 + Flask (`motor_cc/`, integrado via Blueprint em `rotas/cc.py` para `/cc` e `/api/cc/*`).
- **Front-End:** `templates/cc.html`, `static/css/cc/cc.css`, `static/css/cc/ficha.css` e `static/js/cc/`, seguindo estética **Old School Clássico de Livro (Marfim Quente & Nanquim Grafite Suave)** com suporte ao Modo Escuro (`Grimório Noturno`) e design **Mobile-First** otimizado para celulares.
- **Base de Dados em JSON (`dados/cc/`):** Todas as regras, tabelas, raças, classes, magias, equipamentos e mapeamento da ficha convertidos para arquivos `.json` estruturados e validados.
- **Materiais de Referência (`pdf_fonte/cc/` e `ref/cc/`):**
  - `pdf_fonte/cc/` — Livro completo do Jogador (1ª Edição Brasileira) para referência local (ignorado pelo Git).
  - `ref/cc/` — Recortes temáticos em PDF para conversão gradual, **um arquivo por vez** (ignorado pelo Git).
- **Scripts de Extração e Validação (`scripts/cc/`):** Scripts Python de extração, normalização e validação cruzada dos JSONs em `dados/cc/` e do motor `motor_cc/`.
- **Testes (`tests/cc/`):** Suíte automatizada rodando em `unittest` junto aos demais testes do repositório.
- **Governança (`controleprojeto/cc/`):** `escopo.md`, `pendencias.md`, `finalizado.md`, logs sequenciais em `finalizado/` (`01.md`, `02.md`, ...) e propostas futuras em `sugestoes/`.

---

## 3. Fases Macro de Execução

| Fase | Descrição | Estratégia |
| :--- | :--- | :--- |
| **Fase 0** | Estruturação de Pastas, Governança e Rota `/cc` | Criar `dados/cc/`, `controleprojeto/cc/`, `ref/cc/`, `pdf_fonte/cc/`, `motor_cc/`, `scripts/cc/`, `static/js/cc/` e tela inicial `/cc`. *(Concluído)* |
| **Fase 1** | Conversão dos PDFs de `ref/cc/` para JSONs em `dados/cc/` | Um recorte PDF por vez (Atributos/SIEGE, Raças, Classes, Equipamentos, Magias, Ficha), sempre com script gerador e validador em `scripts/cc/`. *(Concluído)* |
| **Fase 2** | Motor de Regras C&C (`motor_cc/`) e API (`/api/cc/*`) | Regras de atributos (Primários/Secundários, modificadores, rolagens/distribuição), Raças, Classes, Multiclasse/Classe-e-Meia, Progressão 1–24, PV, CA, BpA, Equipamentos, Carga, Magias e geração procedural/manual com `seed`. *(Concluído)* |
| **Fase 3** | Interface Web (`/cc`) e Visualização da Ficha | Montador interativo passo a passo + visualização limpa e imprimível da ficha de Castles & Crusades + avanço de nível na ficha pronta. *(Concluído)* |
| **Fase 4** | Exportadores (`.txt`, `.docx` e `.pdf`) | Geração de arquivos prontos para mesa (texto, documento editável e PDF preenchido com trava somente leitura). *(Concluído)* |
| **Fase 5** | Suíte de Testes Integrados e Casos de Borda C&C | Cobertura completa em `tests/cc/` validando matemática, raças, classes, multiclasse, progressão 1–24, rotas Flask e exportadores. *(Concluído)* |

---

## 4. Regras Operacionais e Versionamento Git Automático

- **Atributos e Rastreabilidade:** Os 4 modos de geração de atributos (`Old School: 3d6 em ordem`, `Clássico: 3d6`, `Heróico: 4d6` e `Distribuído: 62 pontos`) governam também o **Gerador Procedural** (`/api/cc/procedural` e painel em `/cc`) com rolagens 100% aleatórias (sem viés) e sempre imprimem o método utilizado no cabeçalho da ficha gerada (Web, `.txt`, `.docx` e `.pdf`).
- **Regra Obrigatória de Commit e Push Automáticos (espelhada em `AGENTS.md`):**
  > Sempre que qualquer tarefa ou alteração for concluída e testada/validada no projeto, **sem perguntar antes**, deve-se executar em sequência:
  > 1. `git status --short` (confirmar ausência de arquivos temporários ou PDFs fonte expostos).
  > 2. `git add .`
  > 3. `git commit -m "<mensagem clara em pt-BR alinhada exatamente com o que foi feito>"`
  > 4. `git push` para sincronizar imediatamente com `origin/main`.
