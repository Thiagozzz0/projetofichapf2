# Portal Multi-Sistema de Fichas RPG — Pathfinder 2E & Castles & Crusades (Flask)

Projeto em **Python + Flask** para criação interativa e procedural de fichas de RPG, unificado pelo portal inicial (`/`) com suporte completo e isolado a dois sistemas:

- **Pathfinder 2ª Edição (`/pf2`):** níveis 1 a 5, sistema ABCD, 72 conceitos procedurais, perícias, talentos, magias/foco/rituais, companheiros/familiares, Regras da Casa (`dados/pf2/houserules/`) e exportação em `.pdf` oficial (4 páginas + referência), `.docx` e `.txt`.
- **Castles & Crusades — 1ª Edição Brasileira (`/cc`):** níveis 1 a 24, 4 modos de geração de atributos (`Old School 3d6 em ordem`, `Clássico 3d6`, `Heróico 4d6` e `Distribuído 62 pontos`), Sistema SIEGE, 7 raças, 13 classes, Sobrecarga (SB), 378 magias/Grimório e exportação somente leitura em PDF Oficial, Ficha Texto (PDF P&B), `.docx` e `.txt`.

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
├── README.md                     # Documentação geral do projeto e governança
├── requirements.txt              # Dependências Python (`Flask`, `PyMuPDF` e `gunicorn`)
├── controleprojeto/              # Gestão e rastreabilidade das entregas (pf2/ e cc/)
│   ├── README.md
│   ├── pf2/                      # Escopo, pendências, finalizado/, sugestões e `Prompt.md` do PF2E
│   └── cc/                       # Escopo, pendências, finalizado/ e sugestões do C&C
├── dados/                        # Regras, tabelas, templates e houserules em JSON por sistema
│   ├── pf2/                      # Dados PF2E (Livro Básico, expansões/, templates/ e houserules/)
│   └── cc/                       # Dados Castles & Crusades (JSONs e templates/ficha_oficial_cc.pdf)
├── motor/                        # Pacote central dos motores de regras por sistema
│   ├── __init__.py
│   ├── motor_pf2/                # Motor procedural de regras PF2E
│   │   ├── __init__.py
│   │   ├── biografia_pericias.py
│   │   ├── combate_matematica.py
│   │   ├── companheiros.py
│   │   ├── dados.py
│   │   ├── divindades.py
│   │   ├── equipamentos.py
│   │   ├── exportacao/           # Exportadores modulares (.txt, .docx e .pdf oficial)
│   │   │   ├── __init__.py
│   │   │   ├── comum.py
│   │   │   ├── exportar_docx.py
│   │   │   ├── exportar_pdf.py
│   │   │   └── exportar_txt.py
│   │   ├── gerador.py
│   │   ├── magias.py
│   │   ├── regras_atributos.py
│   │   ├── regras_casa.py
│   │   ├── talentos.py
│   │   └── util.py
│   └── motor_cc/                 # Motor Castles & Crusades
│       ├── __init__.py
│       ├── atributos.py
│       ├── combate.py
│       ├── dados.py
│       ├── equipamentos.py
│       ├── exportacao/           # Exportadores modulares (.txt, Ficha Texto PDF, .docx e .pdf oficial)
│       │   ├── __init__.py
│       │   ├── comum.py
│       │   ├── exportar_docx.py
│       │   ├── exportar_pdf.py
│       │   ├── exportar_txt.py
│       │   ├── exportar_txt_pdf.py
│       │   └── pdf_oldschool.py
│       ├── gerador.py
│       ├── magias.py
│       └── procedural.py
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

Para manter rastreabilidade total da evolução do projeto e evitar desvios durante o desenvolvimento, toda a governança multi-sistema fica centralizada em [`controleprojeto/`](controleprojeto/README.md):

- **Pathfinder 2e (`controleprojeto/pf2/`):** [`escopo.md`](controleprojeto/pf2/escopo.md), [`pendencias.md`](controleprojeto/pf2/pendencias.md), [`finalizado.md`](controleprojeto/pf2/finalizado.md), [`sugestoes/`](controleprojeto/pf2/sugestoes/README.md) e o direcionamento inicial em [`Prompt.md`](controleprojeto/pf2/Prompt.md).
- **Castles & Crusades (`controleprojeto/cc/`):** [`escopo.md`](controleprojeto/cc/escopo.md), [`pendencias.md`](controleprojeto/cc/pendencias.md), [`finalizado.md`](controleprojeto/cc/finalizado.md) e [`sugestoes/`](controleprojeto/cc/sugestoes/README.md).
- **Histórico numerado (`finalizado/`):** Cada entrega concluída cria um arquivo sequencial `XX.md` com **data e hora**, resumo objetivo, arquivos afetados e validações executadas, referenciado no `finalizado.md` do respectivo sistema.

---

## 4. Como Executar e Testar o Projeto

Com **Python 3** e o ambiente virtual `.venv` configurados:

```bash
# Instalar dependências e iniciar o servidor Flask local (http://127.0.0.1:5000)
pip install -r requirements.txt
.venv\Scripts\python.exe app.py

# Executar toda a suíte de testes (PF2e + Castles & Crusades)
.venv\Scripts\python.exe -m unittest discover tests

# Ou executar separadamente por sistema
.venv\Scripts\python.exe -m unittest discover tests/pf2
.venv\Scripts\python.exe -m unittest discover tests/cc
```

Para regenerar ou validar os JSONs individuais a partir dos PDFs de referência em `ref/pf2/` e `ref/cc/`, utilize os scripts em [`scripts/pf2/`](scripts/pf2) e [`scripts/cc/`](scripts/cc), além das suítes `scripts/pf2/validar_motor_procedural.py` e `scripts/pf2/validar_casos_borda_pf2e.py`.
