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

- [ ] **Obra-Prima e Itens Mágicos (`+1` a `+3`) com Efeito Real** *(Backlog)*
  - Suporte mecânico por arma/armadura em `calcular_ataques` / `calcular_ca` e seleção na Lojinha/UI.

---

## 5. Inconsistências (Auditoria Multiclasse / Classe-e-Meia / Épico)

- [ ] **Disposição conflitante em Multiclasse/Classe-e-Meia e sorteio aleatório ignorando 2ª/3ª classe** (`motor/motor_cc/gerador.py`)
  - Validar a disposição escolhida contra restrições de todas as classes da combinação (Paladino, Druida, Assassino) e gerar aviso em conflitos.
  - No sorteio `disposicao_id="aleatorio"`, considerar a interseção de disposições válidas de todas as `classes_ids` em vez de apenas `classe_id`.
- [ ] **Lutador Nv. 20+ em `modo_equipamentos="procedural"` sem `maestria_arma_id` + seletores manuais épicos** (`motor/motor_cc/gerador.py`, UI `/cc`)
  - Selecionar automaticamente `maestria_arma_id` quando `gerar_ficha_cc` usa `modo_equipamentos="procedural"` para Lutador Nv. 20+.
  - Adicionar na criação manual seletores para *Maestria em Armas (Nv. 20+)* do Lutador e *Bônus de Atributo Nv. 19+* (`FOR`/`DES`) do Combatente.
- [ ] **`Espaço de Batalha` (Combatente Nv. 13+) aplicado na CA** (`motor/motor_cc/gerador.py`, `motor/motor_cc/progressao.py`)
  - Aplicar efetivamente `+1` em `combate.ca` quando o Combatente (Simples, Multiclasse ou Principal em Classe-e-Meia) atingir Nv. 13+ e não estiver usando arma de duas mãos.
- [ ] **Regra de empilhamento do Bônus Épico de Atributo Nv. 15 em Multiclasse** (`motor/motor_cc/habilidades_calculadas.py`)
  - Definir e aplicar o limite quando duas ou mais classes de uma Multiclasse compartilham o mesmo atributo principal (ex.: `Combatente / Explorador` acumulando `+2` FOR no Nv. 15).
- [ ] **Divergências de prévia na UI Manual (`/cc`) para Nv. 15+ e Multiclasse** (`static/js/cc/magias.js`, `static/js/cc/equipamentos.js`)
  - Considerar o `+1` épico de INT/SAB (Nv. 15+) na prévia de espaços bônus de magia em `_espacosPorClasseCliente`.
  - Permitir escolher a mesma magia compartilhada separadamente em cada classe conjuradora na Etapa 5 (remover deduplicação global por `id`).
  - Considerar `+1` FOR épico (Nv. 15/19) no cálculo de `CS` da Lojinha e exibir o *Movimento Rápido* do Lutador na prévia de deslocamento.
