# Arquitetura do Motor de Regras — D&D 3.5 (`motor/motor_dnd35/`)

Documento técnico vivo com os contratos e decisões de arquitetura do motor do módulo **Dungeons & Dragons 3.5**, para revisão contínua durante o desenvolvimento incremental (**Nível 1 → 5 → 10 → 15 → 20**).

---

## 1. Princípio Central: Resolvedor de Bônus Tipados (`motor/motor_dnd35/bonus.py`)

No D&D 3.5, quase todo valor derivado (Atributos, CA, Ataques, Dano, Testes de Resistência, Perícias, Iniciativa, Agarrar) recebe modificadores de fontes heterogêneas com regras específicas de empilhamento.

### Estrutura de um Modificador
```python
Modificador(
    valor=2,
    tipo="racial",          # normalizado para minúsculas
    fonte="Elfo (Destreza)",
    condicao=None,          # se preenchido (ex.: "contra venenos"), fica listado à parte
)
```

### Regras Oficiais de Empilhamento
- **Condicionais (`condicao` não vazia):** nunca somam no `total` fixo; ficam na lista `condicionais` para exibição clara na ficha.
- **Penalidades (`valor < 0`):** acumulam todas entre si, exceto se houver duas ou mais com a **mesma `(tipo, fonte)` não vazia** — nesse caso prevalece a penalidade mais severa (`min(valor)`).
- **Bônus que SEMPRE acumulam (`valor > 0`):**
  - `esquiva`, `sem_tipo`, `racial`, `sinergia`
- **Bônus de `circunstancia`:** acumulam entre si **apenas quando vêm de fontes diferentes**; se tiverem a mesma `fonte` não vazia, prevalece o maior.
- **Bônus tipados que NÃO acumulam (`TIPOS_NAO_ACUMULAVEIS`):**
  - `armadura`, `escudo`, `armadura_natural`, `deflexao`, `melhoria`, `moral`, `sorte`, `competencia`, `sagrado`, `profano`, `intuitivo`, `alquimico`, `tamanho`, `resistencia`, `inerente` (e qualquer outro tipo nomeado desconhecido por padrão conservador).
  - Prevalece apenas o **maior `valor`** por `tipo`; os demais ficam registrados em `sobrepostos`.

### Contrato de Retorno (`resolver_bonus` / `AcumuladorBonus.resolver`)
```python
{
    "base": int,
    "bonus_total": int,
    "total": int,
    "ativos": [dict, ...],       # modificadores efetivamente somados
    "sobrepostos": [dict, ...],  # modificadores anulados por outro maior do mesmo tipo
    "condicionais": [dict, ...], # modificadores situacionais
}
```

---

## 2. Módulo de Atributos e Modificadores (`motor/motor_dnd35/atributos.py`)

Consome `dados/dnd35/atributos.json` e `dados/dnd35/racas.json`.

### Constantes e Funções Base
- `ORDEM_ATRIBUTOS = ("forca", "destreza", "constituicao", "inteligencia", "sabedoria", "carisma")`
- `NIVEIS_AUMENTO_ATRIBUTO = (4, 8, 12, 16, 20)`
- `calcular_modificador(valor: int) -> int`: `(int(valor) - 10) // 2` (cobre corretamente valores baixos/ímpares negativos: `9 -> -1`, `8 -> -1`, `7 -> -2`).
- `aumentos_permitidos_por_nivel(nivel: int) -> int`: quantidade de marcos `[4, 8, 12, 16, 20]` atingidos até `nivel`.

### Suporte aos 9 Métodos Oficiais (`rolar_atributos_dnd35`)
1. `padrao_4d6_descarta_menor` (`4d6`, descarta 1 menor, distribuição livre)
2. `compra_por_pontos_padrao` (Point Buy `25` pontos, tabela oficial `8` a `18`)
3. `compra_por_pontos_opcional` (Point Buy `15`, `22`, `28` ou `32` pontos)
4. `valores_de_elite` (`[15, 14, 13, 12, 10, 8]`)
5. `jogada_flutuante` (`4d6` descarta menor + 1 re-rolagem única do menor dado mantido, mantendo o maior)
6. `personagens_organicos` (`4d6` descarta menor na ordem fixa + re-rolagem da menor habilidade mantendo maior + troca opcional entre 2 atributos)
7. `personagens_padrao_personalizados` (`3d6` livre com re-rolagem completa se `soma_mod <= -3` ou `max < 12`)
8. `personagens_padrao_aleatorios` (`3d6` em ordem fixa com a mesma regra de re-rolagem completa)
9. `personagens_poderosos` (`5d6` descarta 2 menores, livre, re-rolagem completa se `soma_mod <= +2` ou `max < 15`)

### Validação de Compra por Pontos e Sugestões Procedurais
- `calcular_custo_point_buy(valores, pontos_disponiveis=25)`: valida presença dos 6 atributos, intervalo `[8, 18]`, tabela oficial de custos e saldo.
- `sugerir_alocacao_atributos(valores, prioridades)`: distribui os 6 valores do maior para o menor conforme ordem de prioridade da classe.
- `sugerir_point_buy(prioridades, pontos_disponiveis=25)`: aloca orçamento válido respeitando o teto `18` e a prioridade da classe (reutilizado pelo modo Procedural e pelo botão "Gerar / Sugerir" do modo Manual).

### Cálculo Final dos Atributos (`calcular_atributos_finais`)
Para cada atributo em `ORDEM_ATRIBUTOS`:
1. Parte do `base` informado.
2. Acumula via `AcumuladorBonus`:
   - Ajuste racial (`tipo="racial"`, `fonte=f"Raça: {raca_nome}"`)
   - Aumento por nível (`tipo="sem_tipo"`, `fonte="Aumento por Nível"`) — validado contra `aumentos_permitidos_por_nivel(nivel)`
   - `modificadores_extras` (itens de melhoria, efeitos mágicos, penalidades)
3. Aplica o piso oficial de D&D 3.5:
   - Se `inteligencia` sofreu penalidade racial negativa, garante mínimo `3` (regra de PJ inteligente do *Livro do Jogador*).
   - Garante mínimo `1` em qualquer atributo.
4. Retorna valor final, modificador e o detalhamento completo do `AcumuladorBonus`.

---

## 3. Módulo de Raças (`motor/motor_dnd35/racas.py`)

Consome `dados/dnd35/racas.json` e `bonus.py`:
- `obter_raca(raca_id)`: validação e busca segura por ID.
- `modificadores_resistencia_raciais(raca_id)`: traduz `bonus_resistencias` (`todos`, `medo_moral`, `veneno`, `magias_e_similares`, `encantamento`, `ilusoes`) para objetos `Modificador` (separando os fixos, como Halfling `+1`, dos condicionais, como Anão `+2 contra venenos`).
- `calcular_tracos_raciais(raca_id, mod_inteligencia=0, nivel=1)`: consolida tamanho, deslocamento, visão, classe favorecida, talento/perícia extra (Humano), idiomas básicos/adicionais, proficiências e habilidades raciais.

---

## 4. Módulo de Classes — Marco Nível 1 (`motor/motor_dnd35/classes.py`)

Consome `dados/dnd35/classes.json`, `dados/dnd35/equipamentos.json`, `racas.py` e `bonus.py`:
- `obter_classe(classe_id)` e `validar_tendencia_classe(classe_id, tendencia)`.
- `calcular_pv_nivel_1(classe_id, mod_constituicao, modificadores_extras=None)`: DV cheio no 1º nível + `mod_con` + extras via `AcumuladorBonus`, com piso oficial `>= 1`.
- `calcular_pontos_pericia_nivel_1(classe_id, mod_inteligencia, raca_id=None)`: aplica `max(1, base_classe + mod_int) * 4` e soma bônus racial do 1º nível (`+4` para Humano).
- `calcular_resistencias_base(classe_id, atributos_finais, raca_id=None, nivel=1, modificadores_extras=None)`: resolve Fortitude (`CON`), Reflexos (`DES`) e Vontade (`SAB`) com bônus base da classe, atributo, modificadores raciais e extras via `AcumuladorBonus`.
- `rolar_ouro_inicial(classe_id, modo="rolar", seed=None)`: suporta `rolar`, `media` e `maximo` para todas as 11 classes (incluindo o caso especial do Monge: `5d4 PO`, média `12.5`).
- `calcular_classe_nivel_1(...)`: consolida todos os cálculos de 1º nível da classe (incluindo BBA, ataques iterativos, proficiências, habilidades de nível 1 e bloco inicial de conjuração).

---

## 5. Módulo de Perícias (`motor/motor_dnd35/pericias.py`)

Consome `dados/dnd35/pericias.json`, `classes.py`, `racas.py` e `bonus.py`:
- **Decisão de escopo:** no **Marco Nível 1**, **não aplicamos sinergias** (que só ativam a partir de 5 graduações); sinergias ficam reservadas para o **Marco Nível 5**.
- `obter_pericia(pericia_id)`, `pericias_de_classe(classe_id)` e `limites_graduacao(nivel)` (`classe = nivel + 3`, `cruzada = (nivel + 3) / 2`).
- `modificadores_pericia_raciais(raca_id)`: converte `bonus_pericias` em `Modificador` (incluindo `esconder_se_tamanho` como `tipo="tamanho"` e bônus condicionais do Anão/Gnomo).
- `validar_distribuicao_pericias(...)`: valida inteiros em classe (`1 pt = 1 grad`), múltiplos de `0.5` em cruzadas (`2 pts = 1 grad`), `falar_idioma` (`1 pt` Bardo / `2 pts` demais), tetos e orçamento.
- `calcular_pericias_personagem(...)`: calcula todas as 45 perícias com `AcumuladorBonus`, respeita `somente_treinado` (`pode_testar=False` / `total=None`), meia-graduação truncada no bônus (`int(grad)`), e penalidade de armadura (`normal` `1x` e `dobro` `2x` em Natação).
- `sugerir_distribuicao_pericias(...)`: aloca pontos automaticamente nas perícias de classe prioritárias (usado pelo Gerador Procedural e pelo botão "Gerar / Sugerir").

---

## 6. Módulo de Talentos (`motor/motor_dnd35/talentos.py`)

Consome `dados/dnd35/talentos.json`, `classes.py`, `racas.py` e `bonus.py`:
- `slots_talentos_nivel_1(classe_id, raca_id=None, nivel=1)`: calcula talentos gerais (`1`), racial (Humano `+1`), automáticos de classe (`mago -> escrever_pergaminho`, `ranger -> rastrear`, `monge -> ataque_desarmado_aprimorado`) e bônus selecionável de classe (`guerreiro` com filtro `talento_adicional_guerreiro`; `monge` entre `agarrar_aprimorado` ou `ataque_atordoante` ignorando pré-requisitos).
- `verificar_pre_requisitos_talento(...)` e `listar_talentos_elegiveis(...)`: validam `atributos_min`, `bba_min`, `nivel_personagem_min`, `nivel_classe_min`, `nivel_conjurador_min`, `pericias_req`, `talentos_req` e `outros_req` (como `expulsar` para Clérigo e `forma_selvagem` para Druida nível 5+).
- `modificadores_de_talentos(talentos_ids)`: converte bônus passivos em `Modificador` (`bonus_pericias`, `fortitude_maior`, `reflexos_rapidos`, `vontade_de_ferro`, `iniciativa_aprimorada`, `vitalidade` `+3 PV`, `esquiva` `+1 CA` condicional).
- `validar_selecao_talentos(...)` e `sugerir_talentos_nivel_1(...)`: validam cadeias no mesmo nível (ex.: Humano `ataque_poderoso -> trespassar`), bloqueiam duplicatas salvo `multiplas_escolhas=True` (`vitalidade`), e sugerem combinações válidas por classe.

---

## 7. Módulos de Equipamentos e Combate (`motor/motor_dnd35/equipamentos.py` e `combate.py`)

Consomem `dados/dnd35/equipamentos.json`, `racas.py` e `bonus.py`:
- **`equipamentos.py`**:
  - Indexa armas (`76`), armaduras (`12`) e escudos (`6`) com busca segura (`obter_arma`, `obter_armadura`, `obter_escudo`).
  - Implementa Tabela 9-1 (`capacidade_carga_forca` em kg + multiplicador de tamanho + `×4` acima de Força 29) e `avaliar_carga` (`leve`, `media`, `pesada`, `sobrecarregado`).
  - `calcular_deslocamento`: trata Movimento Rápido do Bárbaro (`+3m`), redução por armadura/carga (`9->6`, `6->4.5`, `12->9`) e imunidade do Anão (`ignora_penalidade_deslocamento_armadura_carga`).
  - `calcular_equipamento_e_carga`: consolida peso total, pior penalidade entre equipamento e carga, menor teto de Destreza e falha de magia arcana (%).
- **`combate.py`**:
  - `calcular_ca`: calcula **Normal**, **Toque** e **Surpreso** via `AcumuladorBonus(base=10)` respeitando teto de Destreza, penalidade de Destreza negativa na CA Surpreso, tamanho Pequeno (`+1`) e bônus de Sabedoria do Monge (sem armadura/escudo e carga leve).
  - `calcular_iniciativa`, `calcular_agarrar` e `calcular_ataque_arma` (1 mão vs. 2 mãos `1,5x` Força, Acuidade com Arma, à distância, dano Pequeno vs. Médio e penalidade de Escudo de Corpo).
  - `calcular_combate_nivel_1`: consolida todo o bloco tático do personagem.

---

## 8. Módulo de Magia (`motor/motor_dnd35/magias.py`) e Orquestrador (`motor/motor_dnd35/procedural.py`)

- **`magias.py`**:
  - Regra fundamental de atributo mínimo: `pode_conjurar_circulo(valor_atributo, circulo)` exige `valor >= 10 + círculo`. Quando o atributo é insuficiente, tanto os espaços por dia quanto as magias conhecidas daquele círculo são bloqueados/zerados.
  - `magias_bonus_por_atributo`: aplica `1 + (mod - circulo) // 4` apenas para `circulo >= 1` quando o círculo está desbloqueado.
  - `calcular_cd_magia`: `10 + círculo + mod_atributo + extras`.
  - `calcular_falha_magia_arcana`: Bardo ignora armadura leve; Mago/Feiticeiro somam armadura + escudo; divinos `0%`.
  - `calcular_conjuracao_nivel_1` e `sugerir_magias_nivel_1`: tratam Clérigo (+1 espaço de domínio e escolha obrigatória de 2 domínios), Druida, Mago (grimório inicial `3 + mod_int` no 1º círculo), Feiticeiro/Bardo (espontâneo) e Paladino/Ranger (sem conjuração no 1º nível).
- **`procedural.py`**:
  - `gerar_ficha_dnd35_nivel_1(payload)`: orquestra o fluxo completo (Manual ou Híbrido), injetando modificadores de talentos em PV, resistências, perícias, CA e iniciativa, além da penalidade efetiva de armadura/carga nas perícias.
  - `gerar_personagem_procedural_dnd35(...)`: gera personagem completo pronto para mesa com `seed` determinística para qualquer uma das 11 classes e 7 raças.
