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

- [x] **Multiclasse e Classe-e-Meia (Regras Oficiais)** *(Concluído na Etapa 34)*
  - Dados oficiais em `dados/cc/classes03.json` (`multiclasse_e_classe_e_meia`) integrados ao motor `motor_cc/multiclasse.py` e UI `/cc`.
  - Suporte a 2 ou 3 classes (Humanos), Classe-e-Meia (Principal + Apoio), cálculo de XP combinado, DV pelas tabelas oficiais, primários obrigatórios, conjuração combinada e filtros de habilidades de apoio.
- [x] **Progressão de Nível e Botão "Subir de Nível" (Níveis 1 ao 24)** *(Concluído na Etapa 37)*
  - Criação direta em qualquer nível (1–24) e evolução incremental/por salto via botão **"⬆️ Subir de Nível"** na ficha pronta (`/api/cc/subir-nivel`).
  - Rolagem/adição de PV preservando histórico anterior e aplicando incremento fixo pós-nível 10 sem modificador de Constituição.
  - Recálculo progressivo de BpA, ataques, PPE, habilidades desbloqueadas, nível de apoio (Classe-e-Meia) e novos espaços/círculos de magia preservando os feitiços antigos.

---

## 3. Inventário Interativo, Ouro Inicial & Gestão de Sobrecarga (EV/SB)

- [x] **Lojinha de Compras Interativa com Dinheiro Inicial** *(Concluído na Etapa 39)*
  - Rolagem oficial de riqueza inicial por classe (`POST /api/cc/rolar-ouro`, incluindo Multiclasse) com exibição dos dados rolados na Etapa 4.
  - Carteira ao vivo exibindo Ouro Inicial, Gasto, Saldo Restante em `po • pp • pc` e Sobrecarga `SB / CS`, com vitrine categorizada e filtro "apenas itens que cabem no saldo".
- [x] **Gestão Inteligente de Recipientes e Capacidade (EV/SB)** *(Concluído na Etapa 42)*
  - Regra oficial de mitigação de sobrecarga por recipientes (Mochila, Saco, Bolsa de Cinto, Baú, etc.), regra Nota `*` (itens miúdos acima de 10 unidades) e limite de bolsas no cinto (Nota `2`).
  - Painel em tempo real na Etapa 4 (`/cc`) com medidor visual `SB / CS`, impacto no Movimento/Destreza/CA, ocupação por recipiente, aba rápida `Recipientes` na Lojinha, badges nos chips e detalhamento na ficha renderizada (`82/82` testes OK).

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
