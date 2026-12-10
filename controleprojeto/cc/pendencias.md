# Pendências do Projeto — Castles & Crusades (1ª Ed. Brasileira)

Lista viva e priorizada **apenas com o que ainda falta ser feito** no módulo **Castles & Crusades**. Todas as entregas concluídas (Etapas 01 a 43) foram movidas para o histórico em [`finalizado.md`](finalizado.md) e nos logs numerados em [`finalizado/`](finalizado/).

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

- [ ] **Gerador Rápido de Lacaios, NPCs e Monstros** *(Backlog)*
  - Ferramenta de 1 clique para o Mestre gerar guardas, bandidos, cultistas ou NPCs comuns com estatísticas SIEGE, armas e PV prontos para combate.

---

## 4. Inconsistências (Auditoria Raças, Combate & Progressão)

- [ ] **Munições (`flecha`, `flecha_prata`, `virote`) aparecendo na tabela de Ataques** (`motor/motor_cc/combate.py`)
  - Filtrar munições de `calcular_ataques(...)` para que permaneçam apenas no inventário/equipamentos sem gerar linhas quebradas (`Dano: como Arco`).
- [ ] **Armas de arremesso em `armas_projeteis` (`dardo`, `arpao`, `aclis`, `boleadeira`) zerando FOR no dano** (`motor/motor_cc/combate.py`)
  - Aplicar o modificador de `Força` no dano de armas de arremesso, mantendo `mod_dano = 0` apenas para projéteis mecânicos/sopro (arcos, bestas, funda, zarabatana).
- [ ] **Botão "+ Subir de Nível" da ficha pronta sem prompts de escolhas épicas (Nv. 15, 19 e 20)** (`static/js/cc/app.js`)
  - Permitir escolher na evolução direta pela ficha pronta: qual Atributo Primário recebe `+1` no Nv. 15, `FOR`/`DES` no Nv. 19 (Combatente) e arma de *Maestria em Armas* no Nv. 20 (Lutador).