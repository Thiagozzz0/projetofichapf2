# Arquitetura — Área do Mestre (Castle Keeper) de C&C

Guia permanente de construção da Área do Mestre (`/cc/mestre`). Toda entrega nova da área deve seguir este documento para não quebrar o gerador de fichas do jogador (`/cc`) nem os outros sistemas.

---

## 1. Mapa de arquivos (isolamento)

| Camada | Caminho | Observação |
| :--- | :--- | :--- |
| Rotas | `rotas/cc_mestre.py` (`bp_cc_mestre`) | Blueprint próprio, registrado em `rotas/__init__.py`. Não mexe em `rotas/cc.py`. |
| Motor | `motor/motor_cc/mestre/` | Pacote isolado (inclui `util.py` para validações/helpers compartilhados). Pode **ler** `motor.motor_cc`, mas o jogador **nunca** importa o Mestre. |
| Dados | `dados/cc/mestre/` | 1 JSON por gerador + `ferramentas.json` (registro de cards) + `senha.json` (PIN de 4 dígitos). Ver `dados/cc/mestre/README.md`. |
| Template | `templates/cc_mestre.html` | Página única; telas focadas entram como `<section class="ccm-tela" data-ccm-tela="<id>">`. |
| CSS | `static/css/cc/mestre.css` | Prefixo obrigatório `.ccm-`. `cc.css` é apenas carregado para herdar paleta, Modo Escuro, topbar e `.btn-tema`. |
| JS | `static/js/cc/mestre/` | `pin.js` (gate), `app.js` (núcleo), `ui.js` (helpers DOM compartilhados), `resultado.js` (renderizador único), `armazenamento.js` (`localStorage` versionado), `navegacao.js` (hash/Voltar) + 1 arquivo por ferramenta. Não depende de scripts de `/cc`. |
| Testes | `tests/cc/test_cc_mestre.py` | Fundação + 1 classe de teste por ferramenta nova. |

**Único ponto de contato com o jogador:** o botão `🛡️ Escudo do Mestre` no topo de `templates/cc.html`.

---

## 2. Convenções

- **Endpoints:** `GET /cc/mestre` (página) e `/api/cc/mestre/<ferramenta>` (ex.: `POST /api/cc/mestre/nomes`).
- **Registro de cards:** `dados/cc/mestre/ferramentas.json` é a fonte única das 3 seções (`improvisacao`, `combate_regras`, `ritmo_mesa`) e de cada card (`id`, `secao`, `ordem`, `titulo`, `subtitulo`, `status`). Validado em `motor/motor_cc/mestre/dados.py`.
- **Ativar uma ferramenta:** implementar motor (retornando `criar_resultado()`) + JSON + rota via `responder_resultados()` + tela usando `CCMestre.resultado.executar()` + teste, e trocar `status` de `em_breve` para `ativo`.
- **IDs:** `snake_case` sem acento, iguais em JSON, hash da URL (`#nomes`), arquivo JS (`nomes.js`) e módulo Python (`nomes.py`).
- **Mobile-first:** alvos `>= 44px`, `font-size: 16px` em inputs no mobile, sem rolagem horizontal, grade 2 → 3 → 4 colunas.

---

## 3. Status da fundação (`✅ Concluída — 5/5 concluídos`)

> **Legenda:** `✅ Concluído` · `🚧 Incompleto / Parcial` · `⏳ Pendente`

| Passo | Entrega | Status |
| :--- | :--- | :--- |
| **1** | Isolamento limpo de arquivos (rota, pacote, dados, template, CSS, JS, teste base, acesso no `/cc`) | ✅ Concluído (Etapa 97) |
| **1b** | Link opcional no card de C&C em `templates/hub.html` + revisão das 3 falhas da suíte global (`discover tests`) | 🚧 Incompleto |
| **2** | **Contrato único de resultado** dos geradores (`motor/motor_cc/mestre/contrato.py`) + renderizador único no JS (`static/js/cc/mestre/resultado.js`) | ✅ Concluído (Etapa 98) |
| **3** | **Navegação focada** por hash (`#<id>`) com `← Voltar`, suporte ao Voltar do celular e cards `ativo` clicáveis (`static/js/cc/mestre/navegacao.js`) | ✅ Concluído (Etapa 99) |
| **4** | **`localStorage` versionado** (`cc_mestre_v1`) num único módulo (`static/js/cc/mestre/armazenamento.js`) | ✅ Concluído (Etapa 100) |
| **5** | **Testes da fundação** ampliados + 1º gerador real (`Nomes`) provando a arquitetura de ponta a ponta | ✅ Concluído (Etapa 101) |

### Contrato único de resultado (Passo 2 — `versao_contrato: 1`)

**Resultado** (montado **sempre** por `criar_resultado()` em `motor/motor_cc/mestre/contrato.py`):

```json
{
  "versao_contrato": 1,
  "ferramenta": "npcs_civis",
  "titulo": "Haldor, o Moleiro",
  "subtitulo": "Desconfiado",
  "blocos": [
    { "rotulo": "Aparência", "valor": "Mãos enfarinhadas, barba grisalha", "tipo": "texto" },
    { "rotulo": "Bolsos", "valor": ["3 pc", "Chave de ferro torta"], "tipo": "lista" }
  ],
  "texto_copiavel": "Haldor, o Moleiro (Desconfiado)\nAparência: Mãos enfarinhadas, barba grisalha\nBolsos: 3 pc; Chave de ferro torta",
  "parametros": { "genero": "masculino" }
}
```

**Regras do contrato:**

- Campos **exatos** (nenhum ausente, nenhum extra). `titulo` e `texto_copiavel` não vazios; `subtitulo` pode ser `""`.
- `ferramenta` precisa existir em `ferramentas.json`.
- `blocos[].tipo` ∈ `texto` (valor string) | `lista` (lista de strings). `bloco()` detecta listas automaticamente.
- `texto_copiavel` é gerado automaticamente (`Título (Subtítulo)` + `Rótulo: valor` por linha; listas unidas por `; `) quando o gerador não fornece um.
- `parametros` aceita apenas valores simples (texto, número, booleano, nulo) — são reenviados no **Sortear outro** e serão gravados nos **Salvos**.

**Envelope HTTP** de todo gerador (`POST /api/cc/mestre/<ferramenta>`), montado por `montar_resposta()` (1 a 50 resultados, todos da mesma ferramenta):

```json
{ "versao_contrato": 1, "ferramenta": "nomes", "resultados": [ { "...": "resultado" } ] }
```

**Erros:** `{"erro": "mensagem"}` — `400` para `ValueError` do gerador (parâmetro inválido) e `500` para `ContratoInvalido` (bug do gerador). Use `responder_resultados(ferramenta, lambda: [...])` em `rotas/cc_mestre.py` para nunca reimplementar isso.

**Documentação viva:** `GET /api/cc/mestre/contrato` devolve a versão, os tipos de bloco e um exemplo válido.

**Renderizador único no JS** (`static/js/cc/mestre/resultado.js`, carregado após `app.js`):

| Função | Papel |
| :--- | :--- |
| `CCMestre.gerar(id, parametros)` *(em `app.js`)* | `POST` padrão; rejeita com a mensagem de `erro` do backend ou se a resposta sair do contrato. |
| `CCMestre.resultado.executar(alvo, id, parametros, { aoSalvar })` | Fluxo completo: carregando → gerar → renderizar, com **🎲 Sortear outro** reenviando os mesmos `parametros`. |
| `CCMestre.resultado.renderizar(alvo, resultados, { aoSortear, aoSalvar })` | Desenha 1..N cartões com **📋 Copiar** (sempre) e **☆ Salvar** (quando `aoSalvar` existe — ligado no Passo 4). |
| `normalizar`, `textoCopiavel`, `copiar`, `avisar`, `renderizarErro`, `renderizarCarregando` | Utilitários compartilhados (cópia com *fallback* para HTTP sem `clipboard`, aviso `Copiado!`). |

Segurança: o renderizador só usa `textContent` (proibido `innerHTML`, verificado em teste). Módulos compartilhados entram via `CCMestre.definirModulo(nome, modulo)` (não podem ser sobrescritos).

Com esse formato, **Copiar**, **Sortear outro** e **Salvos** são escritos uma única vez e servem a todos os geradores.

---

## 4. Status das ferramentas (`8/13 ativas`)

- **Ativas (`status: "ativo"` — 8/13):**
  - `Improvisação`: `nomes`, `npcs_civis`, `ambientes`, `lugares`, `masmorra`.
  - `Combate & Regras`: `escudo` (**Rolador de Dados** `d4`–`d100` + Sistema SIEGE).
  - `Ritmo de Mesa`: `oraculo` (**Reação, Moral e Oráculo** — `2d6`, Moral, Sim/Não `1d20`, Complicação e `Cena Completa`), `salvos`.
- **Pendentes (`status: "em_breve"` — 5/13):** `rumores`, `lacaios`, `combate`, `consulta`, `loot`.

## 5. Acesso e segurança

- **PIN no servidor:** `/cc/mestre` exige PIN de 4 dígitos lido sem cache de `dados/cc/mestre/senha.json` (`POST /api/cc/mestre/pin`).
- **Sessão Flask:** todas as APIs `/api/cc/mestre/*` (exceto `/pin`, `/pin/status` e `/pin/sair`) exigem `session["cc_mestre_ok"]` via `@bp_cc_mestre.before_request` (HTTP `401` se não autenticado), com cookies `HttpOnly` e `SameSite=Lax`.
- **Em produção:** definir a variável de ambiente `FLASK_SECRET_KEY` para preservar sessões entre reinicializações do servidor.
