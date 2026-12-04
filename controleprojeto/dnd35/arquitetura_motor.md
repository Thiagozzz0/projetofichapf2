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

## 3. Integração Futura no Marco Nível 1

Todos os próximos módulos de `motor/motor_dnd35/` dependerão diretamente desta base:
- **`classes.py`**: recebe `atributos` e calcula PV inicial (DV cheio + `mod_con`), BBA, Fort/Ref/Von base e pontos de perícia (`(base_classe + mod_int) * 4`, mínimo `4` no 1º nível).
- **`pericias.py`**: usa `AcumuladorBonus` para somar graduações + `mod_atributo` + `sinergia` + `racial` + `competencia` + penalidade de armadura.
- **`talentos.py`**: valida pré-requisitos usando atributos finais, BBA, raça, classe e perícias.
- **`combate.py`**: usa `AcumuladorBonus` para CA (`10 + Des + armadura + escudo + natural + deflexao + esquiva + tamanho`), Iniciativa, Ataques e Agarrar.
- **`magias.py`**: usa atributo-chave de conjuração para bônus de magias/dia e CD (`10 + circulo + mod`).
- **`procedural.py`**: reutiliza `rolar_atributos_dnd35`, `sugerir_alocacao_atributos`, `sugerir_point_buy` e validadores dos demais módulos.
