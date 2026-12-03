"""Gerador e validador de dados/dnd35/talentos.json a partir de ref/3.5/3.5 - Talentos.pdf (pp. 87–102)."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
CAMINHO_SAIDA = RAIZ_PROJETO / "dados" / "dnd35" / "talentos.json"
CAMINHO_CLASSES = RAIZ_PROJETO / "dados" / "dnd35" / "classes.json"
CAMINHO_PERICIAS = RAIZ_PROJETO / "dados" / "dnd35" / "pericias.json"

ATRIBUTOS_VALIDOS = {"forca", "destreza", "constituicao", "inteligencia", "sabedoria", "carisma"}
TIPOS_VALIDOS = {"geral", "criacao_de_item", "metamagico"}


def _slugify(texto: str) -> str:
    """Converte um nome em identificador snake_case ASCII."""
    normalizado = unicodedata.normalize("NFKD", texto)
    sem_acentos = "".join(c for c in normalizado if not unicodedata.combining(c))
    return re.sub(r"[^a-zA-Z0-9]+", "_", sem_acentos.lower()).strip("_")


def _pre(
    *,
    bba_min: int | None = None,
    atributos_min: dict[str, int] | None = None,
    talentos_req: list[str] | None = None,
    pericias_req: dict[str, int] | None = None,
    nivel_classe_min: dict[str, int] | None = None,
    nivel_conjurador_min: int | None = None,
    nivel_personagem_min: int | None = None,
    outros_req: list[str] | None = None,
    texto_original: str | None = None,
) -> dict[str, Any]:
    """Constrói o objeto declarativo de pré-requisitos de um talento."""
    return {
        "bba_min": bba_min,
        "atributos_min": atributos_min or {},
        "talentos_req": talentos_req or [],
        "pericias_req": pericias_req or {},
        "nivel_classe_min": nivel_classe_min or {},
        "nivel_conjurador_min": nivel_conjurador_min,
        "nivel_personagem_min": nivel_personagem_min,
        "outros_req": outros_req or [],
        "texto_original": texto_original,
    }


def _talento(
    nome: str,
    tipo: str,
    paginas_livro: str,
    resumo: str,
    beneficio: str,
    *,
    id_custom: str | None = None,
    talento_adicional_guerreiro: bool = False,
    talento_adicional_mago: bool = False,
    multiplas_escolhas: bool = False,
    requer_escolha_alvo: str | None = None,
    ajuste_circulo_magia: int | None = None,
    pre_requisitos: dict[str, Any] | None = None,
    bonus_pericias: dict[str, int] | None = None,
    normal: str | None = None,
    especial: str | None = None,
) -> dict[str, Any]:
    """Cria uma entrada normalizada de talento de D&D 3.5."""
    return {
        "id": id_custom or _slugify(nome),
        "nome": nome,
        "tipo": tipo,
        "paginas_livro": paginas_livro,
        "talento_adicional_guerreiro": talento_adicional_guerreiro,
        "talento_adicional_mago": talento_adicional_mago,
        "multiplas_escolhas": multiplas_escolhas,
        "requer_escolha_alvo": requer_escolha_alvo,
        "ajuste_circulo_magia": ajuste_circulo_magia,
        "pre_requisitos": pre_requisitos or _pre(),
        "bonus_pericias": bonus_pericias or {},
        "resumo": resumo,
        "beneficio": beneficio,
        "normal": normal,
        "especial": especial,
    }


def _regras_gerais() -> dict[str, Any]:
    """Constrói as regras gerais do Capítulo 5 (pp. 87–89)."""
    return {
        "aquisicao": {
            "niveis_personagem": [1, 3, 6, 9, 12, 15, 18],
            "humano_nivel_1": 1,
            "regra_pre_requisitos": "O personagem pode adquirir um talento no mesmo nível em que atende aos pré-requisitos, mas perde o uso do talento se deixar de atendê-los posteriormente.",
            "talentos_adicionais_classe": {
                "guerreiro": "Níveis 1, 2, 4, 6, 8, 10, 12, 14, 16, 18 e 20 (da lista marcada na Tabela 5–1).",
                "mago": "Escrever Pergaminho no 1º nível; talento metamágico, de criação de item ou Dominar Magia nos níveis 5, 10, 15 e 20.",
                "monge": "Ataque Desarmado Aprimorado no 1º nível; escolha especial nos níveis 1, 2 e 6 (sem exigir pré-requisitos).",
                "ranger": "Rastrear (N1), Tolerância (N3) e Estilo de Combate (N2, N6, N11 sem exigir pré-requisitos).",
            },
        },
        "tipos": [
            {"id": "geral", "nome": "Geral", "descricao": "Talentos comuns disponíveis a qualquer personagem que atenda aos pré-requisitos."},
            {"id": "criacao_de_item", "nome": "Criação de Item", "descricao": "Permitem fabricar itens mágicos consumindo 1/25 do preço em XP, 1/2 em matéria-prima e 1 dia por 1.000 PO (mínimo 1 dia)."},
            {"id": "metamagico", "nome": "Metamágico", "descricao": "Alteram magias ocupando espaços de círculo superior. Conjuradores espontâneos levam ação de rodada completa (ou +1 rodada completa)."},
        ],
        "formulas_criacao_item": {
            "pergaminho_po": "nivel_magia * nivel_conjurador * 25",
            "pocao_po": "nivel_magia * nivel_conjurador * 50",
            "varinha_po": "nivel_magia * nivel_conjurador * 750",
            "custo_xp_fracao": "1/25",
            "custo_materia_prima_fracao": "1/2",
            "nivel_0_equivalente": 0.5,
        },
    }


def construir_talentos() -> dict[str, Any]:
    """Constrói o documento completo dados/dnd35/talentos.json."""
    talentos: list[dict[str, Any]] = [
        # --- METAMÁGICOS (9) ---
        _talento(
            "Acelerar Magia", "metamagico", "89",
            "Conjura a magia como ação livre",
            "Conjura magia (tempo de execução <= 1 rodada completa) como ação livre sem provocar ataques de oportunidade; ocupa 4 níveis acima (máx. 1 acelerada por rodada).",
            talento_adicional_mago=True, ajuste_circulo_magia=4,
            especial="Não pode ser aplicado a magias conjuradas espontaneamente (feiticeiros, bardos ou conversão espontânea).",
        ),
        _talento(
            "Ampliar Magia", "metamagico", "89",
            "Dobra a área da magia",
            "Aumenta em 100% as medidas numéricas da área de efeito (explosão, emanação, linha ou dispersão); ocupa 3 níveis acima.",
            talento_adicional_mago=True, ajuste_circulo_magia=3,
        ),
        _talento(
            "Aumentar Magia", "metamagico", "92",
            "Dobra o alcance da magia",
            "Aumenta em 100% o alcance de magias de alcance Curto, Médio ou Longo; ocupa 1 nível acima.",
            talento_adicional_mago=True, ajuste_circulo_magia=1,
        ),
        _talento(
            "Elevar Magia", "metamagico", "94–95",
            "Conjura a magia num nível mais elevado",
            "Prepara/conjura a magia em um círculo superior (até 9º), aumentando efetivamente seu nível real para CDs e interações.",
            talento_adicional_mago=True, ajuste_circulo_magia=0,
            especial="O aumento de círculo é variável (escolhido pelo conjurador até o 9º nível).",
        ),
        _talento(
            "Estender Magia", "metamagico", "96",
            "Dobra a duração da magia",
            "Dobra a duração normal da magia (exceto Concentração, Instantânea ou Permanente); ocupa 1 nível acima.",
            talento_adicional_mago=True, ajuste_circulo_magia=1,
        ),
        _talento(
            "Magia Sem Gestos", "metamagico", "98",
            "Ignora os componentes gestuais da magia",
            "Conjura magias sem componente gestual (evita falha arcana de armadura); ocupa 1 nível acima.",
            talento_adicional_mago=True, ajuste_circulo_magia=1,
        ),
        _talento(
            "Magia Silenciosa", "metamagico", "98",
            "Ignora os componentes verbais da magia",
            "Conjura magias sem componente verbal; ocupa 1 nível acima.",
            talento_adicional_mago=True, ajuste_circulo_magia=1,
            especial="Magias de bardo não podem ser alteradas por Magia Silenciosa.",
        ),
        _talento(
            "Maximizar Magia", "metamagico", "98",
            "Maximiza todas as variáveis numéricas dos efeitos da magia",
            "Todas as variáveis aleatórias numéricas (dano, cura, alvos) atingem o valor máximo possível; ocupa 3 níveis acima.",
            talento_adicional_mago=True, ajuste_circulo_magia=3,
        ),
        _talento(
            "Potencializar Magia", "metamagico", "99",
            "Aumenta em 50% todas as variáveis numéricas dos efeitos da magia",
            "Aumenta em 50% todos os efeitos numéricos variáveis da magia; ocupa 2 níveis acima.",
            talento_adicional_mago=True, ajuste_circulo_magia=2,
        ),

        # --- CRIAÇÃO DE ITEM (8) ---
        _talento(
            "Criar Armaduras e Armas Mágicas", "criacao_de_item", "93",
            "Criar armas, armaduras e escudos mágicos",
            "Encanta armas, armaduras e escudos obra-prima (1 dia por 1.000 PO, 1/25 XP, 1/2 matéria-prima) e permite repará-los pela metade do custo.",
            talento_adicional_mago=True,
            pre_requisitos=_pre(nivel_conjurador_min=5, texto_original="5º nível de conjurador"),
        ),
        _talento(
            "Criar Bastão", "criacao_de_item", "93",
            "Criar bastões mágicos",
            "Cria bastões mágicos (1 dia por 1.000 PO do preço base, 1/25 XP, 1/2 matéria-prima).",
            talento_adicional_mago=True,
            pre_requisitos=_pre(nivel_conjurador_min=9, texto_original="9º nível de conjurador"),
        ),
        _talento(
            "Criar Cajado", "criacao_de_item", "93–94",
            "Criar cajados mágicos",
            "Cria cajados mágicos com 50 cargas (1 dia por 1.000 PO do preço base, 1/25 XP, 1/2 matéria-prima).",
            talento_adicional_mago=True,
            pre_requisitos=_pre(nivel_conjurador_min=12, texto_original="12º nível de conjurador"),
        ),
        _talento(
            "Criar Item Maravilhoso", "criacao_de_item", "94",
            "Criar itens mágicos maravilhosos",
            "Cria e repara itens mágicos maravilhosos (1 dia por 1.000 PO do preço base, 1/25 XP, 1/2 matéria-prima).",
            talento_adicional_mago=True,
            pre_requisitos=_pre(nivel_conjurador_min=3, texto_original="3º nível de conjurador"),
        ),
        _talento(
            "Criar Varinha", "criacao_de_item", "94",
            "Criar varinhas mágicas",
            "Cria varinhas de 50 cargas com magias conhecidas até 4º círculo (preço base = nível magia × NC × 750 PO).",
            talento_adicional_mago=True,
            pre_requisitos=_pre(nivel_conjurador_min=5, texto_original="5º nível de conjurador"),
        ),
        _talento(
            "Escrever Pergaminho", "criacao_de_item", "95",
            "Criar pergaminhos mágicos",
            "Escreve pergaminhos de magias conhecidas (preço base = nível magia × NC × 25 PO).",
            talento_adicional_mago=True,
            pre_requisitos=_pre(nivel_conjurador_min=1, texto_original="1º nível de conjurador"),
            especial="Concedido automaticamente aos magos no 1º nível.",
        ),
        _talento(
            "Forjar Anel", "criacao_de_item", "97",
            "Criar anéis mágicos",
            "Forja e repara anéis mágicos (1 dia por 1.000 PO do preço base, 1/25 XP, 1/2 matéria-prima).",
            talento_adicional_mago=True,
            pre_requisitos=_pre(nivel_conjurador_min=12, texto_original="12º nível de conjurador"),
        ),
        _talento(
            "Preparar Poção", "criacao_de_item", "99",
            "Criar poções mágicas",
            "Prepara poções de magias conhecidas até 3º círculo que visem uma ou mais criaturas (preço base = nível magia × NC × 50 PO).",
            talento_adicional_mago=True,
            pre_requisitos=_pre(nivel_conjurador_min=3, texto_original="3º nível de conjurador"),
        ),

        # --- GERAIS / COMUNS (91) ---
        _talento(
            "Acrobático", "geral", "89",
            "+2 de bônus nos testes de Saltar e Acrobacia",
            "Recebe +2 de bônus em todos os testes de Saltar e Acrobacia.",
            bonus_pericias={"saltar": 2, "acrobacia": 2},
        ),
        _talento(
            "Acuidade com Arma", "geral", "89",
            "Aplica modificador de DES no ataque corporal com armas leves",
            "Usa modificador de Destreza em vez de Força nas jogadas de ataque corporal com armas leves, sabre, chicote, corrente com cravos e armas naturais.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(bba_min=1, outros_req=["Saber usar a arma (conforme Tabela 5–1)"], texto_original="Bônus base de ataque +1"),
        ),
        _talento(
            "Afinidade com Animais", "geral", "89",
            "+2 de bônus nos testes de Adestrar Animais e Cavalgar",
            "Recebe +2 de bônus em todos os testes de Adestrar Animais e Cavalgar.",
            bonus_pericias={"adestrar_animais": 2, "cavalgar": 2},
        ),
        _talento(
            "Agarrar Aprimorado", "geral", "89",
            "+4 nos testes de Agarrar e não provoca ataque de oportunidade",
            "Não provoca ataque de oportunidade ao iniciar Agarrar e recebe +4 em todos os testes de Agarrar.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(atributos_min={"destreza": 13}, talentos_req=["ataque_desarmado_aprimorado"], texto_original="Des 13, Ataque Desarmado Aprimorado"),
            especial="Monge pode escolher no 1º nível sem pré-requisitos.",
        ),
        _talento(
            "Ágil", "geral", "89",
            "+2 de bônus nos testes de Equilíbrio e Arte da Fuga",
            "Recebe +2 de bônus em todos os testes de Equilíbrio e Arte da Fuga.",
            bonus_pericias={"equilibrio": 2, "arte_da_fuga": 2},
        ),
        _talento(
            "Apanhar Objetos", "geral", "89",
            "Apanha uma arma arremessada ou projétil",
            "Quando usa Desviar Objetos com uma mão livre, pode apanhar a arma/projétil (e arremessar de volta imediatamente se for arma de arremesso).",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(atributos_min={"destreza": 15}, talentos_req=["desviar_objetos", "ataque_desarmado_aprimorado"], texto_original="Des 15, Desviar Objetos, Ataque Desarmado Aprimorado"),
        ),
        _talento(
            "Aptidão Mágica", "geral", "89",
            "+2 de bônus nos testes de Identificar Magia e Usar Instrumento Mágico",
            "Recebe +2 de bônus em todos os testes de Identificar Magia e Usar Instrumento Mágico.",
            bonus_pericias={"identificar_magia": 2, "usar_instrumento_magico": 2},
        ),
        _talento(
            "Arquearia Montada", "geral", "89",
            "Sofre metade das penalidades nos ataques à distância sobre montarias",
            "Reduz penalidade de ataque à distância montado de -4 para -2 (movimento dobrado) e de -8 para -4 (corrida).",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(talentos_req=["combate_montado"], pericias_req={"cavalgar": 1}, texto_original="1 graduação em Cavalgar, Combate Montado"),
        ),
        _talento(
            "Ataque Atordoante", "geral", "89, 92",
            "Atordoa a vítima com um ataque desarmado",
            "1/rodada, ataque desarmado obriga alvo vivo a passar em Fortitude (CD 10 + 1/2 nível + mod. SAB) ou ficar atordoado por 1 rodada (1/dia a cada 4 níveis; monge ganha 1/dia por nível de monge).",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(bba_min=8, atributos_min={"destreza": 13, "sabedoria": 13}, talentos_req=["ataque_desarmado_aprimorado"], texto_original="Des 13, Sab 13, Ataque Desarmado Aprimorado, BBA +8"),
            especial="Monge pode escolher no 1º nível sem pré-requisitos.",
        ),
        _talento(
            "Ataque com Escudo Aprimorado", "geral", "92",
            "Conserva o bônus do escudo na CA quando ataca com ele",
            "Ao atacar com um escudo, mantém o bônus de escudo na Classe de Armadura.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(talentos_req=["usar_escudo"], texto_original="Usar Escudo"),
        ),
        _talento(
            "Ataque Desarmado Aprimorado", "geral", "92",
            "Considerado armado quando estiver desarmado",
            "Não provoca ataques de oportunidade ao atacar desarmado e pode optar por causar dano letal ou por contusão.",
            talento_adicional_guerreiro=True,
            especial="Monge recebe gratuitamente no 1º nível.",
        ),
        _talento(
            "Ataque em Movimento", "geral", "92",
            "Pode se deslocar antes e depois de um ataque corporal",
            "Em ação de ataque corporal sem armadura pesada, pode mover-se antes e depois (mínimo 1,5 m cada, até o deslocamento total) sem provocar ataques de oportunidade do alvo.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(bba_min=4, atributos_min={"destreza": 13}, talentos_req=["esquiva", "mobilidade"], texto_original="Des 13, Esquiva, Mobilidade, BBA +4"),
        ),
        _talento(
            "Ataque Giratório", "geral", "92",
            "Realiza um ataque corporal contra cada oponente dentro do alcance",
            "Em ataque total, abdica dos ataques regulares para desferir 1 ataque corporal com seu maior BBA contra cada oponente no alcance.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(bba_min=4, atributos_min={"destreza": 13, "inteligencia": 13}, talentos_req=["especializacao_em_combate", "esquiva", "mobilidade", "ataque_em_movimento"], texto_original="Des 13, Int 13, Especialização em Combate, Esquiva, Mobilidade, Ataque em Movimento, BBA +4"),
        ),
        _talento(
            "Ataque Poderoso", "geral", "92",
            "Substitui bônus de ataque por dano (máximo: BBA)",
            "Antes de atacar, subtrai até seu BBA das jogadas de ataque corporais e adiciona o valor ao dano (2× para armas de duas mãos ou uma mão empunhada com duas mãos; não soma a armas leves exceto naturais/desarmados).",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(atributos_min={"forca": 13}, texto_original="For 13"),
        ),
        _talento(
            "Atlético", "geral", "92",
            "+2 de bônus nos testes de Escalar e Natação",
            "Recebe +2 de bônus em todos os testes de Escalar e Natação.",
            bonus_pericias={"escalar": 2, "natacao": 2},
        ),
        _talento(
            "Atropelar Aprimorado", "geral", "92",
            "+4 nas tentativas de atropelar e o alvo não pode evitar",
            "Alvo não pode evitar a manobra Atropelar e o personagem recebe +4 no teste de Força para derrubá-lo.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(atributos_min={"forca": 13}, talentos_req=["ataque_poderoso"], texto_original="For 13, Ataque Poderoso"),
        ),
        _talento(
            "Auto-Suficiente", "geral", "92",
            "+2 de bônus nos testes de Cura e Sobrevivência",
            "Recebe +2 de bônus em todos os testes de Cura e Sobrevivência.",
            bonus_pericias={"cura": 2, "sobrevivencia": 2},
        ),
        _talento(
            "Bloqueio Ambidestro", "geral", "93",
            "A arma da mão inábil concede +1 de bônus de escudo na CA",
            "Enquanto luta com duas armas ou arma dupla (exceto naturais/desarmados), recebe +1 de escudo na CA (+2 ao lutar defensivamente ou em defesa total).",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(atributos_min={"destreza": 15}, talentos_req=["combater_com_duas_armas"], texto_original="Des 15, Combater com Duas Armas"),
        ),
        _talento(
            "Combate Montado", "geral", "93",
            "Evita ataques contra a montaria com teste de Cavalgar",
            "1/rodada, substitui a CA da montaria pelo resultado de um teste de Cavalgar contra um ataque que a atingiria.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(pericias_req={"cavalgar": 1}, texto_original="1 graduação em Cavalgar"),
        ),
        _talento(
            "Combater com Duas Armas", "geral", "93",
            "Reduz penalidades para combater com duas armas",
            "Reduz a penalidade da mão hábil em 2 e da mão inábil em 6 ao lutar com duas armas.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(atributos_min={"destreza": 15}, texto_original="Des 15"),
            especial="Ranger N2 (Combate com Duas Armas) adquire sem pré-requisitos em armadura leve/sem armadura.",
        ),
        _talento(
            "Combater com Duas Armas Aprimorado", "geral", "93",
            "Adquire um segundo ataque com a mão inábil (-5)",
            "Concede um segundo ataque com a mão inábil sofrendo -5 de penalidade.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(bba_min=6, atributos_min={"destreza": 17}, talentos_req=["combater_com_duas_armas"], texto_original="Des 17, Combater com Duas Armas, BBA +6"),
            especial="Ranger N6 (Combate com Duas Armas) adquire sem pré-requisitos em armadura leve/sem armadura.",
        ),
        _talento(
            "Combater com Duas Armas Maior", "geral", "93",
            "Adquire um terceiro ataque com a mão inábil (-10)",
            "Concede um terceiro ataque com a mão inábil sofrendo -10 de penalidade.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(bba_min=11, atributos_min={"destreza": 19}, talentos_req=["combater_com_duas_armas", "combater_com_duas_armas_aprimorado"], texto_original="Des 19, Combater com Duas Armas Aprimorado, Combater com Duas Armas, BBA +11"),
            especial="Ranger N11 (Combate com Duas Armas) adquire sem pré-requisitos em armadura leve/sem armadura.",
        ),
        _talento(
            "Contramágica Aprimorada", "geral", "93",
            "Contramágica com magias da mesma escola",
            "Permite anular uma magia usando qualquer magia da mesma escola de círculo superior ao da magia alvo.",
        ),
        _talento(
            "Corrida", "geral", "93",
            "Percorre 5× o deslocamento padrão e +4 em Saltar após corrida",
            "Corre a 5× o deslocamento (4× em armadura/carga pesada), conserva DES na CA ao correr e ganha +4 em Saltar com corrida.",
        ),
        _talento(
            "Dedos Lépidos", "geral", "94",
            "+2 de bônus nos testes de Operar Mecanismo e Abrir Fechaduras",
            "Recebe +2 de bônus em todos os testes de Operar Mecanismo e Abrir Fechaduras.",
            bonus_pericias={"operar_mecanismo": 2, "abrir_fechaduras": 2},
        ),
        _talento(
            "Desarme Aprimorado", "geral", "94",
            "+4 nas tentativas de desarme e não provoca ataque de oportunidade",
            "Não provoca ataque de oportunidade ao desarmar, o alvo não pode desarmá-lo em reação e recebe +4 no teste resistido.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(atributos_min={"inteligencia": 13}, talentos_req=["especializacao_em_combate"], texto_original="Int 13, Especialização em Combate"),
            especial="Monge pode escolher no 6º nível sem pré-requisitos.",
        ),
        _talento(
            "Desviar Objetos", "geral", "94",
            "Desvia um ataque à distância por rodada",
            "Com uma mão livre e ciente do ataque, desvia 1 ataque à distância por rodada sem sofrer dano (não é ação).",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(atributos_min={"destreza": 13}, talentos_req=["ataque_desarmado_aprimorado"], texto_original="Des 13, Ataque Desarmado Aprimorado"),
            especial="Monge pode escolher no 2º nível sem pré-requisitos.",
        ),
        _talento(
            "Diligente", "geral", "94",
            "+2 de bônus nos testes de Avaliação e Decifrar Escrita",
            "Recebe +2 de bônus em todos os testes de Avaliação e Decifrar Escrita.",
            bonus_pericias={"avaliacao": 2, "decifrar_escrita": 2},
        ),
        _talento(
            "Dominar Magia", "geral", "94",
            "Prepara magias escolhidas sem grimório",
            "Escolhe um número de magias conhecidas igual ao modificador de Inteligência; pode prepará-las sem consultar o grimório.",
            talento_adicional_mago=True, multiplas_escolhas=True, requer_escolha_alvo="magias",
            pre_requisitos=_pre(nivel_classe_min={"mago": 1}, texto_original="1º nível de mago"),
            especial="Marcado como [ESPECIAL] na descrição da p. 94 e listado entre Talentos Comuns na Tabela 5–1.",
        ),
        _talento(
            "Duro de Matar", "geral", "94",
            "Permanece consciente entre -1 e -9 PV",
            "Estabiliza automaticamente entre -1 e -9 PV e pode agir como incapacitado (1 ação de movimento ou padrão/rodada; ação padrão causa 1 de dano).",
            pre_requisitos=_pre(talentos_req=["tolerancia"], texto_original="Tolerância"),
        ),
        _talento(
            "Encontrão Aprimorado", "geral", "95",
            "+4 nas tentativas de encontrão e não provoca ataque de oportunidade",
            "Não provoca ataque de oportunidade ao tentar Encontrão e recebe +4 no teste resistido de Força.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(atributos_min={"forca": 13}, talentos_req=["ataque_poderoso"], texto_original="For 13, Ataque Poderoso"),
        ),
        _talento(
            "Especialização em Arma", "geral", "95",
            "+2 de bônus no dano com a arma escolhida",
            "Recebe +2 de bônus no dano com o tipo de arma escolhida (inclui ataque desarmado ou Agarrar).",
            talento_adicional_guerreiro=True, multiplas_escolhas=True, requer_escolha_alvo="arma",
            pre_requisitos=_pre(talentos_req=["foco_em_arma"], nivel_classe_min={"guerreiro": 4}, outros_req=["Usar a arma escolhida"], texto_original="Usar a arma escolhida, Foco em Arma, 4º nível de guerreiro"),
        ),
        _talento(
            "Especialização em Arma Maior", "geral", "95",
            "+2 de bônus adicional no dano com a arma escolhida (total +4)",
            "Recebe +2 de bônus adicional no dano com a arma escolhida (acumula com Especialização em Arma).",
            talento_adicional_guerreiro=True, multiplas_escolhas=True, requer_escolha_alvo="arma",
            pre_requisitos=_pre(talentos_req=["foco_em_arma", "foco_em_arma_maior", "especializacao_em_arma"], nivel_classe_min={"guerreiro": 12}, outros_req=["Usar a arma escolhida"], texto_original="Usar a arma escolhida, Foco em Arma Maior, Foco em Arma, Especialização em Arma, 12º nível de guerreiro"),
        ),
        _talento(
            "Especialização em Combate", "geral", "95–96",
            "Substitui bônus de ataque por CA (máximo 5 pontos)",
            "Ao atacar em combate corporal, aplica -1 a -5 (até o limite do BBA) no ataque para somar o mesmo valor como bônus de esquiva na CA.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(atributos_min={"inteligencia": 13}, texto_original="Int 13"),
        ),
        _talento(
            "Esquiva", "geral", "96",
            "+1 de bônus de esquiva na CA contra um oponente escolhido",
            "Escolhe 1 oponente por rodada para receber +1 de bônus de esquiva na CA contra seus ataques.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(atributos_min={"destreza": 13}, texto_original="Des 13"),
        ),
        _talento(
            "Expulsão Adicional", "geral", "96",
            "+4 tentativas diárias de Expulsar/Fascinar",
            "Concede +4 usos diários para cada habilidade de expulsar ou fascinar criaturas.",
            multiplas_escolhas=True,
            pre_requisitos=_pre(outros_req=["Habilidade de expulsar ou fascinar criaturas"], texto_original="Habilidade de expulsar ou fascinar criaturas"),
        ),
        _talento(
            "Expulsão Aprimorada", "geral", "96",
            "+1 nível efetivo para testes de Expulsão",
            "Recebe +1 nível efetivo de classe nos testes de expulsar ou fascinar criaturas.",
            pre_requisitos=_pre(outros_req=["Habilidade de expulsar ou fascinar criaturas"], texto_original="Habilidade de expulsar ou fascinar criaturas"),
        ),
        _talento(
            "Fintar Aprimorado", "geral", "96",
            "Fintar em combate é uma ação de movimento",
            "Realiza testes de Blefar para fintar em combate usando uma ação de movimento (em vez de ação padrão).",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(atributos_min={"inteligencia": 13}, talentos_req=["especializacao_em_combate"], texto_original="Int 13, Especialização em Combate"),
        ),
        _talento(
            "Foco em Arma", "geral", "96",
            "+1 de bônus nas jogadas de ataque com a arma escolhida",
            "Recebe +1 de bônus nas jogadas de ataque com a arma escolhida (inclui ataque desarmado, Agarrar ou raio).",
            talento_adicional_guerreiro=True, multiplas_escolhas=True, requer_escolha_alvo="arma",
            pre_requisitos=_pre(bba_min=1, outros_req=["Usar a arma escolhida"], texto_original="Usar a arma escolhida, BBA +1"),
        ),
        _talento(
            "Foco em Arma Maior", "geral", "96",
            "+1 de bônus adicional nas jogadas de ataque com a arma escolhida",
            "Recebe +1 de bônus adicional nas jogadas de ataque com a arma escolhida (acumula com Foco em Arma).",
            talento_adicional_guerreiro=True, multiplas_escolhas=True, requer_escolha_alvo="arma",
            pre_requisitos=_pre(talentos_req=["foco_em_arma"], nivel_classe_min={"guerreiro": 8}, outros_req=["Usar a arma escolhida"], texto_original="Usar a arma escolhida, Foco em Arma, 8º nível de guerreiro"),
        ),
        _talento(
            "Foco em Magia", "geral", "96",
            "+1 na CD dos testes de resistência contra uma escola de magia",
            "Adiciona +1 na CD dos testes de resistência contra todas as magias da escola escolhida.",
            multiplas_escolhas=True, requer_escolha_alvo="escola_magia",
        ),
        _talento(
            "Foco em Magia Maior", "geral", "96",
            "+1 adicional na CD dos testes de resistência contra uma escola de magia",
            "Adiciona +1 adicional na CD dos testes de resistência da escola escolhida (acumula com Foco em Magia).",
            multiplas_escolhas=True, requer_escolha_alvo="escola_magia",
            pre_requisitos=_pre(talentos_req=["foco_em_magia"], outros_req=["Foco em Magia na escola escolhida"], texto_original="Foco em Magia na escola"),
        ),
        _talento(
            "Foco em Perícia", "geral", "96–97",
            "+3 de bônus nos testes da perícia escolhida",
            "Recebe +3 de bônus em todos os testes da perícia selecionada.",
            multiplas_escolhas=True, requer_escolha_alvo="pericia",
        ),
        _talento(
            "Fortitude Maior", "geral", "97",
            "+2 de bônus nos testes de resistência de Fortitude",
            "Recebe +2 de bônus em todos os testes de resistência de Fortitude.",
        ),
        _talento(
            "Fraudulento", "geral", "97",
            "+2 de bônus nos testes de Disfarces e Falsificação",
            "Recebe +2 de bônus em todos os testes de Disfarces e Falsificação.",
            bonus_pericias={"disfarces": 2, "falsificacao": 2},
        ),
        _talento(
            "Ignorar Componentes Materiais", "geral", "97",
            "Conjura magias ignorando componentes materiais de até 1 PO",
            "Conjura magias sem fornecer componentes materiais cujo custo seja 1 PO ou inferior.",
        ),
        _talento(
            "Imobilização Aprimorada", "geral", "97",
            "+4 nas tentativas de imobilização e não provoca ataque de oportunidade",
            "Desarmado, não provoca ataque de oportunidade ao tentar Imobilizar, ganha +4 no teste resistido e faz um ataque extra imediato se derrubar o alvo.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(atributos_min={"inteligencia": 13}, talentos_req=["especializacao_em_combate"], texto_original="Int 13, Especialização em Combate"),
            especial="Monge pode escolher no 6º nível sem pré-requisitos.",
        ),
        _talento(
            "Iniciativa Aprimorada", "geral", "97",
            "+4 de bônus nos testes de Iniciativa",
            "Recebe +4 de bônus em todos os testes de Iniciativa.",
            talento_adicional_guerreiro=True,
        ),
        _talento(
            "Investida Implacável", "geral", "97",
            "Investidas montadas causam dano dobrado (triplicado com lanças)",
            "Em investida montada, causa o dobro do dano com armas corporais ou o triplo com lanças.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(talentos_req=["combate_montado", "investida_montada"], pericias_req={"cavalgar": 1}, texto_original="1 graduação em Cavalgar, Combate Montado, Investida Montada"),
        ),
        _talento(
            "Investida Montada", "geral", "97",
            "Pode se deslocar antes e depois de uma investida montada",
            "Em investida montada, continua o movimento em linha reta após atacar (até o dobro do deslocamento da montaria) sem provocar ataques de oportunidade do alvo.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(talentos_req=["combate_montado"], pericias_req={"cavalgar": 1}, texto_original="1 graduação em Cavalgar, Combate Montado"),
        ),
        _talento(
            "Investigador", "geral", "97",
            "+2 de bônus nos testes de Obter Informação e Procurar",
            "Recebe +2 de bônus em todos os testes de Obter Informação e Procurar.",
            bonus_pericias={"obter_informacao": 2, "procurar": 2},
        ),
        _talento(
            "Liderança", "geral", "97",
            "Atrai parceiros e seguidores",
            "Permite recrutar parceiro leal e seguidores conforme o valor de Liderança (definido com o Mestre).",
            pre_requisitos=_pre(nivel_personagem_min=6, texto_original="6º nível de personagem"),
        ),
        _talento(
            "Lutar às Cegas", "geral", "98",
            "Jogar novamente chance de falha por camuflagem em combate corporal",
            "Em combate corporal, repete a jogada de falha por camuflagem, não perde DES contra atacantes invisíveis e sofre apenas metade da penalidade de deslocamento na escuridão.",
            talento_adicional_guerreiro=True,
        ),
        _talento(
            "Magia Natural", "geral", "98",
            "Capaz de lançar magias na forma selvagem",
            "Permite conjurar magias (componentes verbais, gestuais, materiais e focos) enquanto transformado pela habilidade Forma Selvagem.",
            pre_requisitos=_pre(atributos_min={"sabedoria": 13}, outros_req=["Habilidade Forma Selvagem"], texto_original="Sab 13, habilidade Forma Selvagem"),
        ),
        _talento(
            "Magia Penetrante", "geral", "98",
            "+2 nos testes de conjurador contra Resistência à Magia",
            "Recebe +2 de bônus nos testes de nível de conjurador para superar Resistência à Magia.",
        ),
        _talento(
            "Magia Penetrante Maior", "geral", "98",
            "+2 adicional nos testes de conjurador contra Resistência à Magia (total +4)",
            "Recebe +2 adicional (acumula com Magia Penetrante) nos testes de conjurador para superar Resistência à Magia.",
            pre_requisitos=_pre(talentos_req=["magia_penetrante"], texto_original="Magia Penetrante"),
        ),
        _talento(
            "Magias em Combate", "geral", "98",
            "+4 nos testes de Concentração para conjurar na defensiva ou agarrado",
            "Recebe +4 de bônus nos testes de Concentração para conjurar na defensiva ou enquanto agarrado/imobilizado.",
            bonus_pericias={"concentracao": 4},
        ),
        _talento(
            "Mãos Leves", "geral", "98",
            "+2 de bônus nos testes de Prestidigitação e Usar Cordas",
            "Recebe +2 de bônus em todos os testes de Prestidigitação e Usar Cordas.",
            bonus_pericias={"prestidigitacao": 2, "usar_cordas": 2},
        ),
        _talento(
            "Mobilidade", "geral", "98",
            "+4 de esquiva na CA contra ataques de oportunidade de movimento",
            "Recebe +4 de bônus de esquiva na CA contra ataques de oportunidade provocados ao entrar ou sair de áreas ameaçadas.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(atributos_min={"destreza": 13}, talentos_req=["esquiva"], texto_original="Des 13, Esquiva"),
        ),
        _talento(
            "Negociador", "geral", "98",
            "+2 de bônus nos testes de Diplomacia e Sentir Motivação",
            "Recebe +2 de bônus em todos os testes de Diplomacia e Sentir Motivação.",
            bonus_pericias={"diplomacia": 2, "sentir_motivacao": 2},
        ),
        _talento(
            "Persuasivo", "geral", "98",
            "+2 de bônus nos testes de Blefar e Intimidação",
            "Recebe +2 de bônus em todos os testes de Blefar e Intimidação.",
            bonus_pericias={"blefar": 2, "intimidacao": 2},
        ),
        _talento(
            "Pisotear", "geral", "98–99",
            "A vítima não pode evitar um atropelamento montado",
            "Alvo não pode evitar Atropelar montado e a montaria desfere um ataque de casco com +4 contra o alvo derrubado.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(talentos_req=["combate_montado"], pericias_req={"cavalgar": 1}, texto_original="1 graduação em Cavalgar, Combate Montado"),
        ),
        _talento(
            "Potencializar Invocação", "geral", "99",
            "Criaturas invocadas recebem +4 For e +4 Con",
            "Criaturas invocadas por magias da subescola Invocar recebem +4 de aprimoramento em Força e Constituição.",
            pre_requisitos=_pre(talentos_req=["foco_em_magia"], outros_req=["Foco em Magia (Conjuração)"], texto_original="Foco em Magia (Conjuração)"),
        ),
        _talento(
            "Prontidão", "geral", "99",
            "+2 de bônus nos testes de Ouvir e Observar",
            "Recebe +2 de bônus em todos os testes de Ouvir e Observar.",
            bonus_pericias={"ouvir": 2, "observar": 2},
        ),
        _talento(
            "Rapidez de Recarga", "geral", "99",
            "Recarrega bestas mais rapidamente",
            "Recarrega besta de mão ou leve como ação livre (permite ataques totais) e besta pesada como ação de movimento.",
            talento_adicional_guerreiro=True, multiplas_escolhas=True, requer_escolha_alvo="arma",
            pre_requisitos=_pre(talentos_req=["usar_armas_simples"], outros_req=["Saber usar a besta escolhida (Usar Arma Simples ou Usar Arma Exótica)"], texto_original="Usar a arma selecionada"),
        ),
        _talento(
            "Rastrear", "geral", "99–100",
            "Utiliza Sobrevivência para seguir rastros com CD > 10",
            "Permite usar Sobrevivência para encontrar e seguir rastros a cada 1,5 km conforme CD da superfície e modificadores.",
            especial="Concedido automaticamente aos rangers no 1º nível.",
        ),
        _talento(
            "Reflexos de Combate", "geral", "100",
            "Ataques de oportunidade adicionais por rodada",
            "Permite ataques de oportunidade adicionais iguais ao mod. de Destreza por rodada e permite ataques de oportunidade mesmo surpreso.",
            talento_adicional_guerreiro=True,
            especial="Monge pode escolher no 2º nível.",
        ),
        _talento(
            "Reflexos Rápidos", "geral", "100",
            "+2 de bônus nos testes de resistência de Reflexos",
            "Recebe +2 de bônus em todos os testes de resistência de Reflexos.",
        ),
        _talento(
            "Saque Rápido", "geral", "100",
            "Saca uma arma como ação livre",
            "Saca arma como ação livre (arma oculta como ação de movimento) e realiza ataques totais com armas de arremesso.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(bba_min=1, texto_original="Bônus base de ataque +1"),
        ),
        _talento(
            "Separar Aprimorado", "geral", "100",
            "+4 nas tentativas de Separar e não provoca ataque de oportunidade",
            "Não provoca ataque de oportunidade ao atacar arma/escudo empunhado por oponente e recebe +4 nessas jogadas de ataque.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(atributos_min={"forca": 13}, talentos_req=["ataque_poderoso"], texto_original="For 13, Ataque Poderoso"),
        ),
        _talento(
            "Sorrateiro", "geral", "100",
            "+2 nos testes de Esconder-se e Furtividade",
            "Recebe +2 de bônus em todos os testes de Esconder-se e Furtividade.",
            bonus_pericias={"esconder_se": 2, "furtividade": 2},
        ),
        _talento(
            "Sucesso Decisivo Aprimorado", "geral", "100",
            "Dobra a margem de ameaça da arma escolhida",
            "Dobra a margem de ameaça de sucesso decisivo da arma escolhida (não acumula com outros efeitos que dobrem a margem).",
            talento_adicional_guerreiro=True, multiplas_escolhas=True, requer_escolha_alvo="arma",
            pre_requisitos=_pre(bba_min=8, outros_req=["Usar a arma escolhida"], texto_original="Usar a arma, BBA +8"),
        ),
        _talento(
            "Tiro Certeiro", "geral", "100",
            "+1 em ataque e dano à distância até 9 metros",
            "Recebe +1 de bônus nas jogadas de ataque e dano com armas à distância contra alvos até 9 metros.",
            talento_adicional_guerreiro=True,
        ),
        _talento(
            "Tiro em Movimento", "geral", "100–101",
            "Pode se deslocar antes e depois de um ataque à distância",
            "Em ataque simples à distância, pode mover-se antes e depois do disparo até o limite do deslocamento total.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(bba_min=4, atributos_min={"destreza": 13}, talentos_req=["esquiva", "mobilidade", "tiro_certeiro"], texto_original="Des 13, Esquiva, Mobilidade, Tiro Certeiro, BBA +4"),
        ),
        _talento(
            "Tiro Longo", "geral", "101",
            "Aumenta incremento de distância em 50% (disparo) ou 100% (arremesso)",
            "Incremento de distância aumenta em +50% para armas de disparo e dobra para armas de arremesso.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(talentos_req=["tiro_certeiro"], texto_original="Tiro Certeiro"),
        ),
        _talento(
            "Tiro Múltiplo", "geral", "101",
            "Dispara duas ou mais flechas simultaneamente",
            "Como ação padrão até 9 m, dispara 2 flechas com -4 na mesma jogada (+1 flecha a cada 5 de BBA acima de +6, máx. 4 com +16 BBA, com -2 cumulativo).",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(bba_min=6, atributos_min={"destreza": 17}, talentos_req=["tiro_certeiro", "tiro_rapido"], texto_original="Des 17, Tiro Certeiro, Tiro Rápido, BBA +6"),
            especial="Ranger N6 (Arquearia) adquire sem pré-requisitos em armadura leve/sem armadura.",
        ),
        _talento(
            "Tiro Preciso", "geral", "101",
            "Anula a penalidade (-4) por disparar em combate corporal",
            "Dispara ou arremessa armas contra alvos engajados em combate corporal sem a penalidade de -4.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(talentos_req=["tiro_certeiro"], texto_original="Tiro Certeiro"),
        ),
        _talento(
            "Tiro Preciso Aprimorado", "geral", "101",
            "Ignora cobertura e camuflagem (exceto totais) à distância",
            "Ataques à distância ignoram bônus de cobertura e falha por camuflagem inferiores a totais e evitam acerto aleatório ao disparar em Agarrar.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(bba_min=11, atributos_min={"destreza": 19}, talentos_req=["tiro_certeiro", "tiro_preciso"], texto_original="Des 19, Tiro Certeiro, Tiro Preciso, BBA +11 (o texto da p. 101 omite um dígito grafando +1)"),
            especial="Ranger N11 (Arquearia) adquire sem pré-requisitos em armadura leve/sem armadura.",
        ),
        _talento(
            "Tiro Rápido", "geral", "101",
            "Um ataque à distância adicional por rodada (-2 em todos)",
            "Em ataque total à distância, realiza 1 disparo extra no maior BBA sofrendo -2 em todos os ataques da rodada.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(atributos_min={"destreza": 13}, talentos_req=["tiro_certeiro"], texto_original="Des 13, Tiro Certeiro"),
            especial="Ranger N2 (Arquearia) adquire sem pré-requisitos em armadura leve/sem armadura.",
        ),
        _talento(
            "Tolerância", "geral", "101",
            "+4 para resistir a dano por contusão de fadiga/clima/corrida e dorme em armadura média",
            "Recebe +4 em testes de Natação (fadiga), Constituição (corrida, marcha forçada, fôlego, fome/sede) e Fortitude (clima/asfixia), e pode dormir de armadura leve ou média sem fadiga.",
            especial="Concedido automaticamente aos rangers no 3º nível.",
        ),
        _talento(
            "Trespassar", "geral", "101",
            "Desfere 1 ataque corporal extra após derrubar um oponente",
            "1/rodada, ao reduzir uma criatura a 0 ou menos PV em combate corporal, realiza um ataque extra imediato com o mesmo bônus contra outro alvo ao alcance.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(atributos_min={"forca": 13}, talentos_req=["ataque_poderoso"], texto_original="For 13, Ataque Poderoso"),
        ),
        _talento(
            "Trespassar Maior", "geral", "101",
            "Trespassar sem limite de ataques por rodada",
            "Como Trespassar, mas sem limite de ataques adicionais por rodada.",
            talento_adicional_guerreiro=True,
            pre_requisitos=_pre(bba_min=4, atributos_min={"forca": 13}, talentos_req=["ataque_poderoso", "trespassar"], texto_original="For 13, Trespassar, Ataque Poderoso, BBA +4"),
        ),
        _talento(
            "Usar Arma Comum", "geral", "102",
            "Não sofre penalidade (-4) nos ataques com uma arma comum específica",
            "Permite atacar normalmente sem a penalidade de -4 com a arma comum selecionada.",
            multiplas_escolhas=True, requer_escolha_alvo="arma",
            especial="Bárbaros, guerreiros, paladinos e rangers sabem usar todas as armas comuns.",
        ),
        _talento(
            "Usar Armas Exóticas", "geral", "102",
            "Não sofre penalidade (-4) nos ataques com uma arma exótica específica",
            "Permite atacar normalmente sem a penalidade de -4 com a arma exótica selecionada.",
            talento_adicional_guerreiro=True, multiplas_escolhas=True, requer_escolha_alvo="arma",
            pre_requisitos=_pre(bba_min=1, outros_req=["For 13 adicionalmente para espada bastarda e machado de guerra anão"], texto_original="BBA +1 (e For 13 para espada bastarda e machado de guerra anão)"),
        ),
        _talento(
            "Usar Armas Simples", "geral", "102",
            "Não sofre penalidade (-4) nos ataques com armas simples",
            "Permite atacar normalmente sem a penalidade de -4 com qualquer arma simples.",
            especial="Todas as classes, exceto druida, monge, ladino e mago, possuem automaticamente.",
        ),
        _talento(
            "Usar Armadura (Leve)", "geral", "102",
            "Não sofre penalidade de armadura nas jogadas de ataque com armaduras leves",
            "Ao usar armadura leve, a penalidade de armadura aplica-se apenas às perícias físicas listadas (não em ataques nem em Cavalgar).",
            especial="Todas as classes, exceto feiticeiro, mago e monge, possuem automaticamente.",
        ),
        _talento(
            "Usar Armadura (Média)", "geral", "102",
            "Não sofre penalidade de armadura nas jogadas de ataque com armaduras médias",
            "Permite usar armaduras médias sem aplicar penalidade de armadura nos ataques.",
            pre_requisitos=_pre(talentos_req=["usar_armadura_leve"], texto_original="Usar Armadura (leve)"),
            especial="Bárbaros, bardos (apenas leve), clérigos, druidas, guerreiros e paladinos sabem usar armaduras médias (observação: no PDF bardo é listado no texto da p. 102, embora no Cap. 3 p. 28 bardo use apenas leves).",
        ),
        _talento(
            "Usar Armadura (Pesada)", "geral", "102",
            "Não sofre penalidade de armadura nas jogadas de ataque com armaduras pesadas",
            "Permite usar armaduras pesadas sem aplicar penalidade de armadura nos ataques.",
            pre_requisitos=_pre(talentos_req=["usar_armadura_leve", "usar_armadura_media"], texto_original="Usar Armadura (leve), Usar Armadura (média)"),
            especial="Clérigos, guerreiros e paladinos possuem automaticamente.",
        ),
        _talento(
            "Usar Escudo", "geral", "102",
            "Não sofre penalidade de escudo nas jogadas de ataque",
            "Permite usar broquel, escudo pequeno e escudo grande sofrendo apenas as penalidades padrão.",
            especial="Bárbaros, bardos, clérigos, druidas, guerreiros, paladinos e rangers possuem automaticamente.",
        ),
        _talento(
            "Usar Escudo de Corpo", "geral", "102",
            "Sabe usar escudos de corpo",
            "Permite usar escudo de corpo sofrendo apenas as penalidades padrão.",
            pre_requisitos=_pre(talentos_req=["usar_escudo"], texto_original="Usar Escudo"),
            especial="Guerreiros recebem automaticamente no 1º nível.",
        ),
        _talento(
            "Vitalidade", "geral", "102",
            "+3 pontos de vida",
            "Concede +3 pontos de vida adicionais.",
            multiplas_escolhas=True,
            especial="Pode ser escolhido diversas vezes; seus efeitos se acumulam.",
        ),
        _talento(
            "Vontade de Ferro", "geral", "102",
            "+2 de bônus nos testes de resistência de Vontade",
            "Recebe +2 de bônus em todos os testes de resistência de Vontade.",
        ),
    ]

    talentos.sort(key=lambda t: t["nome"])

    return {
        "metadados": {
            "sistema": "Dungeons & Dragons 3.5",
            "edicao": "3.5 — Livro do Jogador (PT-BR)",
            "arquivo_fonte": "ref/3.5/3.5 - Talentos.pdf",
            "paginas_livro": "87–102",
            "total_paginas_pdf": 16,
            "versao_schema": 1,
            "idioma": "pt-BR",
        },
        "regras_gerais": _regras_gerais(),
        "talentos": talentos,
    }


def validar_talentos(dados: dict[str, Any]) -> None:
    """Valida integridade referencial de pré-requisitos, tipos e cruzamento com classes/perícias."""
    assert dados["metadados"]["sistema"] == "Dungeons & Dragons 3.5"
    assert dados["metadados"]["versao_schema"] == 1

    classes_data = json.loads(CAMINHO_CLASSES.read_text(encoding="utf-8"))
    ids_classes = {c["id"] for c in classes_data["classes"]}
    pericias_data = json.loads(CAMINHO_PERICIAS.read_text(encoding="utf-8"))
    ids_pericias = {p["id"] for p in pericias_data["pericias"]}

    talentos = dados["talentos"]
    assert len(talentos) == 109, f"Esperados 109 talentos (92 gerais + 8 criação + 9 metamágicos), obtido {len(talentos)}"
    por_id = {t["id"]: t for t in talentos}
    assert len(por_id) == len(talentos), "IDs duplicados em talentos.json"

    for t in talentos:
        assert t["tipo"] in TIPOS_VALIDOS
        pre = t["pre_requisitos"]
        assert set(pre["atributos_min"].keys()).issubset(ATRIBUTOS_VALIDOS), f"Atributo inválido em {t['id']}"
        for req_tid in pre["talentos_req"]:
            assert req_tid in por_id, f"Talento pré-requisito inexistente '{req_tid}' em {t['id']}"
            assert req_tid != t["id"], f"Auto-dependência em {t['id']}"
        for req_pid in pre["pericias_req"]:
            assert req_pid in ids_pericias, f"Perícia pré-requisito inexistente '{req_pid}' em {t['id']}"
        for req_cid in pre["nivel_classe_min"]:
            assert req_cid in ids_classes, f"Classe pré-requisito inexistente '{req_cid}' em {t['id']}"
        for bp_pid in t["bonus_pericias"]:
            assert bp_pid in ids_pericias, f"Perícia de bônus inexistente '{bp_pid}' em {t['id']}"

        if t["tipo"] == "metamagico":
            assert isinstance(t["ajuste_circulo_magia"], int) and t["ajuste_circulo_magia"] >= 0
            assert t["talento_adicional_mago"] is True
        elif t["tipo"] == "criacao_de_item":
            assert pre["nivel_conjurador_min"] is not None and pre["nivel_conjurador_min"] >= 1
            assert t["talento_adicional_mago"] is True

    # Verifica ausência de ciclos no grafo de pré-requisitos
    visitados: dict[str, int] = {}

    def _tem_ciclo(tid: str) -> bool:
        estado = visitados.get(tid, 0)
        if estado == 1:
            return True
        if estado == 2:
            return False
        visitados[tid] = 1
        for dep in por_id[tid]["pre_requisitos"]["talentos_req"]:
            if _tem_ciclo(dep):
                return True
        visitados[tid] = 2
        return False

    for tid in por_id:
        assert not _tem_ciclo(tid), f"Ciclo detectado em pré-requisitos envolvendo {tid}"

    assert sum(1 for t in talentos if t["tipo"] == "geral") == 92
    assert sum(1 for t in talentos if t["tipo"] == "criacao_de_item") == 8
    assert sum(1 for t in talentos if t["tipo"] == "metamagico") == 9
    assert por_id["tiro_preciso_aprimorado"]["pre_requisitos"]["bba_min"] == 11


def main() -> None:
    """Gera `dados/dnd35/talentos.json`, recarrega do disco e valida."""
    dados = construir_talentos()
    CAMINHO_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    CAMINHO_SAIDA.write_text(
        json.dumps(dados, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    recarregado = json.loads(CAMINHO_SAIDA.read_text(encoding="utf-8"))
    validar_talentos(recarregado)
    lista = recarregado["talentos"]
    guerreiro_qtd = sum(1 for t in lista if t["talento_adicional_guerreiro"])
    mago_qtd = sum(1 for t in lista if t["talento_adicional_mago"])
    print(f"OK — {CAMINHO_SAIDA.relative_to(RAIZ_PROJETO)} gerado e validado com sucesso!")
    print(
        f"Total: {len(lista)} | Gerais: 92 | Criação de Item: 8 | Metamágicos: 9 | "
        f"Bônus Guerreiro: {guerreiro_qtd} | Bônus Mago: {mago_qtd}"
    )


if __name__ == "__main__":
    main()
