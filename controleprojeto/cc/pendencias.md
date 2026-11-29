# Pendências do Projeto — Castles & Crusades (1ª Ed. Brasileira)

Lista viva e priorizada de pendências, melhorias planejadas e expansões do módulo **Castles & Crusades**. Tudo o que já foi concluído encontra-se registrado em [`finalizado.md`](finalizado.md) e nos logs numerados em [`finalizado/`](finalizado/).

---

## 1. Concluído na Fase de Fundação e Lançamento (Etapas 01 a 32)

- [x] **Materiais de Referência e Conversão para JSON** (`ref/cc/` → `dados/cc/`):
  - Magias (regras, listas 0–9 e 378 descrições A–V em `magias01.json`, `magias02.json`, `magias03.json`).
  - Mapeamento vetorial da Ficha Oficial (`dados/cc/estrutura_ficha.json` e template PDF).
  - Classes 01, 02 e 03 (todas as 13 classes + regras de multiclasse e classe-e-meia).
  - Raças, linhagens de meio-elfo, tendências, equipamentos e tabelas de sobrecarga.
- [x] **Motor de Regras (`motor_cc/`) e API (`/api/cc/*`)**:
  - Atributos com 4 métodos oficiais (Old School 3d6 em ordem, Clássico 3d6, Heróico 4d6 e Distribuído 62 pts).
  - Sistema SIEGE (CB 12/18), cálculo de CA com Destreza destacada (`Des`), BpA e PV (3 regras de HP).
  - Procedural completo com suporte a valores aleatórios e geração rápida.
- [x] **Interface Web (`/cc`) e Exportadores**:
  - UI responsiva mobile-first com abas (Passo a Passo vs Gerador Rápido).
  - Estética **Old School Preto & Branco Clássico de Livro** (fontes `EB Garamond` e `Cinzel`, molduras duplas, faixas pretas e modo escuro).
  - Exportação em `.txt`, `.docx`, Ficha Texto PDF e PDF Oficial Vetorial com Anexo e Referência Completa integrada.
- [x] **Arquitetura Modular e Governança**:
  - Simetria de pastas, Blueprint Flask isolado (`rotas/cc.py`), divisão de JS/CSS e 21 testes automatizados específicos de C&C.

---

## 2. Regras Oficiais Avançadas & Progressão de Nível

- [ ] **Multiclasse e Classe-e-Meia (Regras Oficiais)** *(Backlog / Alta Prioridade)*
  - Aproveitar os dados já catalogados em `dados/cc/classes03.json` (`multiclasse_e_classe_e_meia`).
  - Suporte à seleção de duas classes (ex.: Combatente/Mago, Trapaceiro/Clérigo) ou Classe-e-Meia na UI e motor.
  - Cálculo automático de XP combinado, divisão de Dados de Vida, atributos primários combinados e regras de uso de armas/armaduras.
- [ ] **Progressão de Nível e Botão "Subir de Nível" (Níveis 1 ao 24)** *(Backlog)*
  - Permitir criar o personagem diretamente em qualquer nível ou avançar nível na ficha pronta.
  - Rolagem/adição de PV por nível (com respeito à virada pós-nível 9/10 para acréscimo fixo sem modificador de Con).
  - Recálculo progressivo do BpA, slots de magias e habilidades destravadas por nível.

---

## 3. Inventário Interativo, Ouro Inicial & Gestão de Sobrecarga (EV/SB)

- [ ] **Lojinha de Compras Interativa com Dinheiro Inicial** *(Backlog)*
  - Rolar riqueza inicial por classe (ex.: Guerreiro `3d4 × 10 PO`, Mago `2d4 × 10 PO`) antes ou durante a compra de equipamentos.
  - Dedução dinâmica de PO, PP e PC à medida que armas, armaduras e suprimentos são comprados.
- [ ] **Gestão Inteligente de Recipientes e Capacidade (EV/SB)** *(Backlog)*
  - Regra de mitigação de sobrecarga por recipientes (Mochila, Sacola, Cinturão) conforme regras oficiais de capacidade.
  - Cálculo em tempo real do Total de EV vs Limites de Sobrecarga (SB) e Carga Significativa (CS), com alertas de penalidade de movimento e desvantagens.

---

## 4. Grimório Interativo & Preparação de Magias Diárias

- [ ] **Tomo de Feitiços / Grimório Interativo na Web** *(Backlog)*
  - Modal ou gaveta visual com pesquisa, filtro por Círculo (Truques, 1º, 2º...) e descrição completa dos feitiços (tempo, alcance, duração, resistência).
  - Controle de **Magias Preparadas no Dia**: permitir ao jogador marcar quais feitiços estão memorizados, respeitando o limite diário de slots do conjurador.

---

## 5. Ficha Viva na Mesa & VTT Leve (Sistema SIEGE)

- [ ] **Rolador 1-Clique do Sistema SIEGE** *(Backlog)*
  - Clicar no atributo primário ou secundário para rolar `d20 + Mod + Nível` contra CB 12 ou CB 18 automaticamente, com feedback visual de resultado.
- [ ] **Rolagens Rápidas de Ataque e Dano de Armas** *(Backlog)*
  - Clicar na arma equipada para rolar o ataque (`d20 + BpA + Mod`) e o dano com 1 toque.
- [ ] **Rastreador de PV e Recursos na Sessão** *(Backlog)*
  - Controles não-destrutivos de Pontos de Vida atuais/máximos e anotações rápidas na ficha web sem perder o estado.

---

## 6. Persistência & Fichas Editáveis

- [ ] **Salvar e Carregar Fichas (`.json` e LocalStorage)** *(Backlog)*
  - Salvar lista de personagens no navegador (`localStorage`) para troca e edição rápida.
  - Botões de "Exportar JSON" e "Importar JSON" para backup e compartilhamento de fichas.
- [ ] **Campos Interativos Preenchíveis no PDF Oficial (AcroForm)** *(Backlog)*
  - Adicionar campos de formulário PDF interativos nas caixas principais (PV atuais, itens, anotações) para quem preenche no Adobe Reader, tablet ou navegador.

---

## 7. Ferramentas para o Mestre (Castle Keeper - CK)

- [ ] **Gerador Rápido de Lacaios, NPCs e Monstros** *(Backlog)*
  - Ferramenta de 1 clique para o Mestre gerar guardas, bandidos, cultistas ou NPCs comuns com estatísticas SIEGE, armas e PV prontos para combate.
