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

## 4. Fidelidade Mecânica de Classe & Equipamentos

- [ ] **Quadros Calculados de Habilidades-Chave e Níveis Épicos (13–24)** *(Backlog)*
  - Exibir valores prontos para o nível atual em *Afastar Mortos-Vivos* (Clérigo/Paladino), *Ataque pelas Costas* (Trapaceiro), *Ataque Furtivo* (Assassino) e aplicar *Bônus de Atributo* nos níveis épicos (13–24).
- [ ] **Obra-Prima e Itens Mágicos (`+1` a `+3`) com Efeito Real** *(Backlog)*
  - Suporte mecânico por arma/armadura em `calcular_ataques` / `calcular_ca` e seleção na Lojinha/UI.
- [ ] **Refino de Avisos em Multiclasse/Classe-e-Meia** *(Backlog)*
  - Validar escudo contra `obter_proficiencias_combinadas_cc` (cobrindo restrições parciais de Trapaceiro, Assassino, Druida, Bardo e Explorador) e alertar sobre penalidade de armadura em habilidades furtivas.
