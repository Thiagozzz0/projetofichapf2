# Gerador Procedural de Fichas — Pathfinder 2E (Flask)

Projeto em **Python + Flask** para geração procedural completa de fichas de jogadores de **Pathfinder 2ª Edição (Livro Básico)** — indo desde a matemática básica dos atributos (sistema ABCD) até todos os detalhes finais (equipamentos, cálculo de volume, classe de armadura, pontos de vida, ataques, perícias, talentos e magias), entregando a ficha pronta para o jogador usar.

---

## 1. Conceito e Fluxo de Criação Procedural

O sistema combina escolhas principais do jogador com automação procedural guiada por **Subclasse / Conceito ("norte" do personagem)** para garantir fichas mecanicamente válidas, coerentes e prontas para jogo:

1. **Ancestralidade e Herança** *(Escolha do usuário)*
   - Aplica PV base, tamanho, velocidade, traços, idiomas, sentidos e melhorias/defeitos ancestrais de atributo.
2. **Biografia / Antecedente** *(Escolha manual ou Geração Procedural)*
   - O jogador pode escolher manualmente uma biografia ou deixar o sistema gerar uma opção condizente com a classe e o conceito do personagem.
3. **Classe e Subclasse / Conceito ("Norte")** *(Escolha do usuário)*
   - O jogador escolhe uma das 12 classes básicas e um conceito de build/atuação (ex.: *Guerreiro → Combatente de 2 Espadas*, *Guerreiro → Arqueiro*, *Guerreiro → Escudeiro*, etc.).
4. **Atributos e Melhorias Livres (ABCD)** *(Manual, Aleatório ou Procedural)*
   - Aplica base 10 + Ancestralidade (**A**) + Biografia (**B**) + Classe (**C**) + 4 melhorias livres (**D**), permitindo escolher manualmente cada bônus livre (Ancestralidade, Biografia e os 4 de 1º nível), sorteá-los aleatoriamente ou deixá-los no modo procedural guiado pelo conceito.
5. **Perícias e Talentos** *(Geração Procedural)*
   - Seleciona perícias treinadas e talentos (**Ancestralidade, Classe, Perícia e Gerais**) respeitando pré-requisitos e em sinergia com o conceito.
6. **Equipamentos e Magias** *(Geração Procedural)*
   - Compra armas, armadura, escudo e equipamentos iniciais dentro do orçamento de **15 po (150 pp / 1.500 pc)**, calcula Volume/Sobrecarga e, para conjuradores, define tradição, truques e magias iniciais.
7. **Matemática Final da Ficha**
   - Consolida PV, CA, Testes de Resistência, Percepção, CDs, bônus de ataque/dano por arma, velocidade final e inventário pronto para uso na interface Web.

---

## 2. Estrutura de Pastas do Projeto

```text
.
├── app.py                        # Fábrica Flask enxuta (PORTAL, ASSETS e registro de Blueprints)
├── rotas/                        # Blueprints modulares (comum.py, hub.py, pf2.py, cc.py)
├── Prompt.md                     # Contexto e direcionamento inicial do projeto
├── README.md                     # Documentação geral do projeto e governança
├── requirements.txt              # Dependências Python (Flask>=3.0,<4.0 e PyMuPDF>=1.24)
├── controleprojeto/              # Gestão e rastreabilidade das entregas (pf2/ e cc/)
│   ├── README.md
│   ├── pf2/                      # Escopo, pendências, finalizado/ e sugestões do PF2E
│   └── cc/                       # Escopo, pendências, finalizado/ e sugestões do C&C
├── dados/                        # Regras, tabelas, templates e houserules em JSON por sistema
│   ├── pf2/                      # Dados PF2E (Livro Básico, expansões/, templates/ e houserules/)
│   └── cc/                       # Dados Castles & Crusades (JSONs e templates/ficha_oficial_cc.pdf)
├── motor_pf2/                    # Pacote Python do motor procedural de regras PF2E
│   ├── __init__.py
│   ├── biografia_pericias.py
│   ├── combate_matematica.py
│   ├── companheiros.py
│   ├── dados.py
│   ├── divindades.py
│   ├── equipamentos.py
│   ├── exportacao/               # Exportadores modulares (.txt, .docx e .pdf oficial)
│   │   ├── __init__.py
│   │   ├── comum.py
│   │   ├── exportar_docx.py
│   │   ├── exportar_pdf.py
│   │   └── exportar_txt.py
│   ├── gerador.py
│   ├── magias.py
│   ├── regras_atributos.py
│   ├── regras_casa.py
│   ├── talentos.py
│   └── util.py
├── motor_cc/                     # Pacote Python do motor Castles & Crusades
│   ├── __init__.py
│   ├── atributos.py
│   ├── combate.py
│   ├── dados.py
│   ├── equipamentos.py
│   ├── exportacao/               # Exportadores modulares (.txt, Ficha Texto PDF, .docx e .pdf oficial)
│   │   ├── __init__.py
│   │   ├── comum.py
│   │   ├── exportar_docx.py
│   │   ├── exportar_pdf.py
│   │   ├── exportar_txt.py
│   │   ├── exportar_txt_pdf.py
│   │   └── pdf_oldschool.py
│   ├── gerador.py
│   ├── magias.py
│   └── procedural.py
├── pdf_fonte/                    # PDFs completos fonte (não versionados no Git)
├── ref/                          # PDFs fragmentados por sistema (`pf2/` e `cc/`) para conversão
├── scripts/                      # Scripts Python de extração e validação por sistema
│   ├── pf2/                      # Geradores de JSON e suítes `validar_*.py` do PF2E
│   └── cc/                       # Geradores e validadores de JSON do C&C
├── static/                       # Ativos estáticos do Front-End (convenção padrão Flask)
│   ├── css/
│   │   ├── hub.css               # Estilo do portal inicial (`/`)
│   │   ├── pf2/                  # `ficha.css`, `montador.css`, `mobile.css` e `tema.css`
│   │   └── cc/                   # `cc.css` e `ficha.css` (Old School AD&D + Mobile-First)
│   ├── img/                      # Brasões e ícones (`pf2e-logo.png`, `icone-pf2.png`, `icone-cc.png`)
│   └── js/
│       ├── shared/               # `tema.js` (alternância de tema claro/escuro compartilhada)
│       ├── pf2/                  # Scripts modulares da ficha PF2E
│       └── cc/                   # Scripts modulares da ficha C&C
├── templates/                    # Templates HTML renderizados pelo Flask
│   ├── hub.html                  # Portal inicial de escolha do sistema (`/`)
│   ├── pf2.html                  # Interface e ficha oficial de Pathfinder 2E (`/pf2`)
│   └── cc.html                   # Interface e ficha Old School de Castles & Crusades (`/cc`)
└── tests/                        # Suíte de testes padrão unittest / pytest
    ├── __init__.py
    ├── pf2/                      # Testes unitários, expansões e integração do PF2E
    └── cc/                       # Testes unitários, procedurais e exportadores do C&C
```

---

## 3. Sistema de Registro e Controle de Alterações (`controleprojeto/`)

Para manter rastreabilidade total da evolução do projeto e evitar desvios durante o desenvolvimento, toda a documentação viva fica centralizada em [`controleprojeto/`](controleprojeto/):

- **[`controleprojeto/escopo.md`](controleprojeto/escopo.md):** Documento-mestre com o escopo completo, fluxo de regras, arquitetura e fases do projeto.
- **[`controleprojeto/pendencias.md`](controleprojeto/pendencias.md):** Checklist de todas as etapas pendentes (conversões de PDF para JSON, modelagem de conceitos, backend Flask, templates, testes e expansões futuras).
- **[`controleprojeto/finalizado.md`](controleprojeto/finalizado.md):** Índice cronológico geral das entregas já concluídas.
- **[`controleprojeto/sugestoes/`](controleprojeto/sugestoes/README.md):** Catálogo de sugestões técnicas e melhorias mapeadas para evoluções futuras (níveis 2–20, motor de regras e interface).
- **[`controleprojeto/finalizado/`](controleprojeto/finalizado/):** Pasta dedicada para o registro individual de **cada alteração, atualização ou etapa finalizada** no projeto.
  - **Padrão de nomenclatura:** Arquivos Markdown numerados sequencialmente (`01.md`, `02.md`, `03.md`, ...).
  - **Conteúdo obrigatório em cada arquivo:**
    - **Data e hora** exatas da conclusão da alteração/etapa;
    - **Resumo objetivo** do que foi implementado ou alterado;
    - **Arquivos criados/modificados** e validações executadas.

> Sempre que uma nova parte do projeto for concluída, um novo arquivo `XX.md` deve ser criado em `controleprojeto/finalizado/` e referenciado no índice `controleprojeto/finalizado.md` (atualizando também `controleprojeto/pendencias.md`).

---

## 4. Status de Conversão dos Dados (`ref/` → `dados/`)

Os PDFs de referência estão sendo convertidos **um por vez** para garantir fidelidade às tabelas, caixas de texto e regras do Pathfinder 2E:

| PDF de Origem (`ref/`) | Destino JSON (`dados/`) | Conteúdo | Status |
| :--- | :--- | :--- | :--- |
| `ref/Tools.pdf` | `dados/equipamentos.json` | Moedas, Volume, Armaduras, Escudos, Armas, Equipamentos de Aventura, Kits de Classe, Alquímicos, Mágicos, Fórmulas, Serviços, Animais e Tamanhos | Concluído (`02.md`) |
| `ref/Anc Race.pdf` | `dados/ancestralidades_biografias.json` | Regras de criação, Ancestralidades, Heranças, Talentos de Ancestralidade e Biografias | Concluído (`04.md`) |
| `ref/Classes 01.pdf` | `dados/classes01.json` | Regras gerais do Cap. 3, visão geral das 12 classes e dados completos de Alquimista, Bárbaro, Bardo e Campeão (`172` talentos) | Concluído (`06.md` / `07.md`) |
| `ref/Classes 02.pdf` | `dados/classes02.json` | Dados completos de Clérigo, Druida, Feiticeiro e Guerreiro (`197` talentos) | Concluído (`07.md`) |
| `ref/Classes 03.pdf` | `dados/classes03.json`, `dados/companheiros_familiares.json`, `dados/arquetipos_multiclasse.json` | Dados completos de Ladino, Mago, Monge e Patrulheiro (`204` talentos), Companheiros Animais/Familiares e Arquétipos Multiclasse (`12` arquétipos, `85` talentos) | Concluído (`08.md`) |
| `ref/Skill sfots.pdf` | `dados/pericias.json` | Perícias, ações treinadas/destreinadas e graus de proficiência | Concluído (`05.md`) |
| `ref/Gifts.pdf` | `dados/talentos.json` | Talentos Gerais (`17`) e Talentos de Perícia (`100` em `18` grupos) | Concluído (`09.md`) |
| `ref/Enchanced 01.pdf` | `dados/magias01.json` | Cap. 7 (Parte 1): regras gerais, 4 listas completas (`779` entradas / `379` únicas) e `220` descrições A–M | Concluído (`10.md`) |
| `ref/Enchacent02.pdf` | `dados/magias02.json` | Cap. 7 (Parte 2): `159` descrições M–Z (`379/379` combinado), quadro Servo Invisível, `158` Magias de Foco, Regras/Tabelas de Rituais e `20` Rituais | Concluído (`11.md`) |
| `ref/Compendium specific tools.pdf` | `dados/itens_magicos_tesouros.json` | Runas, materiais preciosos, itens alquímicos completos e tesouros | Adiado (futuro) |
| `ref/Sheet Update.pdf` | `dados/estrutura_ficha.json` | Estrutura oficial das 4 páginas da ficha (`pp. 580–583`), legendas, fórmulas de cálculo, `18` linhas de perícia cruzadas com `pericias.json` e contrato `modelo_ficha_vazia` | Concluído (`12.md`) |
| *Etapa 2 (Conceitos)* | `dados/conceitos_subclasses.json` | `72` conceitos ("nortes", `6` por classe) para todas as `12` classes com mapeamento procedural de subclasses PF2E, atributos, biografias, perícias, talentos, equipamentos (`15 po`) e magias | Concluído (`13.md` / `20.md` / `47.md`) |
| *Etapa 2B (Divindades)* | `dados/divindades.json` | `20` divindades do Livro Básico, `37` domínios, tendências aceitas, armas prediletas, perícias divinas, fontes e magias de clérigo | Concluído (`22.md`) |
| *Etapa 3B (Companheiros)* | `motor/companheiros.py` | Geração matemática de Companheiro Animal Jovem (Druida/Patrulheiro) e Familiar Aprimorado/Padrão (Mago/Druida/Talentos) | Concluído (`22.md`) |
| *Etapa 5 (Casos de Borda)* | `scripts/validar_casos_borda_pf2e.py` | Suíte unitária de casos de borda PF2E (CA/Limite DES, `Barulhenta`/`Flexível`/`Ferro Desimpedido`, `Propulsiva`, idiomas, `Duro de Matar`, mochila/carga, divindades obrigatórias/opcionais, efeitos de talentos ancestrais/gerais e companheiros) | Concluído (`21.md` / `23.md`) |
| *Etapa 3 (Motor & Flask)* | `motor/`, `app.py`, `templates/index.html` | Motor procedural PF2E (1º nível, `seed` opcional), API REST Flask e tela simples de teste | Concluído (`14.md`) |
| *Etapa 4 (Front-End & Export)* | `templates/`, `static/`, `motor/exportacao/`, `requirements.txt` | Interface completa em 4 páginas inspirada na ficha oficial (`pp. 580–583`), impressão e download `.pdf` oficial do livro (`dados/templates/ficha_oficial_pf2e.pdf`), `.docx` e `.txt` | Concluído (`16.md` / `25.md`) |

---

## 5. Como Regenerar e Validar os Dados Atuais

Com **Python 3** instalado, é possível regenerar e validar a integridade dos arquivos JSON executando:

```bash
python scripts/pf2/gerar_equipamentos_json.py
python scripts/pf2/gerar_ancestralidades_biografias_json.py
python scripts/pf2/gerar_pericias_json.py
python scripts/pf2/gerar_classes_01_json.py
python scripts/pf2/gerar_classes_02_json.py
python scripts/pf2/gerar_classes_03_json.py
python scripts/pf2/gerar_companheiros_familiares_json.py
python scripts/pf2/gerar_arquetipos_multiclasse_json.py
python scripts/pf2/gerar_talentos_json.py
python scripts/pf2/gerar_magias_01_json.py
python scripts/pf2/gerar_magias_02_json.py
python scripts/pf2/gerar_estrutura_ficha_json.py
python scripts/pf2/gerar_conceitos_subclasses_json.py
python scripts/pf2/gerar_divindades_json.py
python scripts/pf2/gerar_regras_especificas_json.py
python -m unittest discover -s tests -v
python scripts/pf2/validar_motor_procedural.py
python scripts/pf2/validar_casos_borda_pf2e.py
```

Para instalar dependências e iniciar o servidor Flask local (interface completa com exportação em `.docx`, `.txt` e impressão em `http://127.0.0.1:5000`):

```bash
pip install -r requirements.txt
python app.py
```

Os scripts verificam todas as contagens das tabelas dos respectivos capítulos, unicidade de IDs e integridade estrutural dos dados. *(Observação: para executar o aplicativo Web e o motor basta instalar `requirements.txt`; apenas o extrator histórico `scripts/pf2/gerar_magias_01_json.py` requer `PyMuPDF` caso você queira re-extrair esse PDF do zero.)*
