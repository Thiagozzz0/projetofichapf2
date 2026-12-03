"""Gerador e validador de dados/dnd35/pericias.json a partir de ref/3.5/3.5 - Perícias.pdf (pp. 61–86)."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
CAMINHO_SAIDA = RAIZ_PROJETO / "dados" / "dnd35" / "pericias.json"
CAMINHO_CLASSES = RAIZ_PROJETO / "dados" / "dnd35" / "classes.json"

ATRIBUTOS_VALIDOS = {"forca", "destreza", "constituicao", "inteligencia", "sabedoria", "carisma", None}
PENALIDADES_VALIDAS = {"nenhuma", "normal", "dobro"}


def _slugify(texto: str) -> str:
    """Converte um nome em identificador snake_case ASCII."""
    normalizado = unicodedata.normalize("NFKD", texto)
    sem_acentos = "".join(c for c in normalizado if not unicodedata.combining(c))
    return re.sub(r"[^a-zA-Z0-9]+", "_", sem_acentos.lower()).strip("_")


def _sinergia(
    origem: str,
    destino: str,
    condicao: str | None = None,
    tipo_destino: str = "pericia",
) -> dict[str, Any]:
    """Cria uma entrada declarativa de sinergia (+2 com 5+ graduações)."""
    return {
        "pericia_origem": origem,
        "graduacoes_minimas": 5,
        "pericia_destino": destino,
        "tipo_destino": tipo_destino,
        "bonus": 2,
        "condicao": condicao,
    }


def _regras_gerais(sinergias: list[dict[str, Any]]) -> dict[str, Any]:
    """Constrói regras gerais do Capítulo 4 (pp. 61–66, 76–77)."""
    return {
        "aquisicao_e_limites": {
            "custo_pericia_classe": 1,
            "graduacao_por_ponto_outra_classe": 0.5,
            "graduacao_max_classe": "nivel_personagem + 3",
            "graduacao_max_outra_classe": "(nivel_personagem + 3) / 2",
            "multiplicador_nivel_1": 4,
            "minimo_pontos_por_nivel": 1,
            "humano_bonus_nivel_1": 4,
            "humano_bonus_por_nivel": 1,
            "observacao_tabela_4_1": "Na Tabela 4–1 (p. 62) da edição PT-BR há um erro tipográfico listando Ranger com 4 + Int; o valor correto conforme o Capítulo 3 (p. 56) e errata oficial é 6 + Int.",
        },
        "sem_critico_natural": True,
        "escolher_10_e_20": {
            "escolher_10": "Disponível quando o personagem não está sob ameaça ou distração (não se aplica a Usar Instrumento Mágico nem a Prestar Auxílio).",
            "escolher_20": "Disponível quando há tempo suficiente (20× o tempo normal) e a perícia não acarreta consequências negativas em caso de falha.",
        },
        "prestar_auxilio": {
            "cd_base": 10,
            "bonus_concedido": 2,
            "tipo_bonus": "circunstancia",
            "escolher_10_permitido": False,
        },
        "testes_resistidos": "Maior resultado vence; em empate vence o maior modificador de perícia; se persistir empate, rola-se novamente.",
        "tabela_cds_referencia": [
            {"dificuldade": "Muito fácil", "cd": 0, "exemplo": "Ver alguém grande em plena vista (Observar)"},
            {"dificuldade": "Fácil", "cd": 5, "exemplo": "Escalar uma corda com nós (Escalar)"},
            {"dificuldade": "Médio", "cd": 10, "exemplo": "Ouvir um guarda se aproximar (Ouvir)"},
            {"dificuldade": "Difícil", "cd": 15, "exemplo": "Sabotar a roda de uma carroça (Operar Mecanismo)"},
            {"dificuldade": "Desafiador", "cd": 20, "exemplo": "Nadar em água revolta (Natação)"},
            {"dificuldade": "Formidável", "cd": 25, "exemplo": "Abrir uma fechadura padrão (Abrir Fechaduras)"},
            {"dificuldade": "Heroico", "cd": 30, "exemplo": "Saltar um abismo de 9 metros (Saltar)"},
            {"dificuldade": "Praticamente impossível", "cd": 40, "exemplo": "Rastrear tropa de orcs em solo firme após 24h de chuva (Sobrevivência)"},
        ],
        "sinergias": sinergias,
        "idiomas_e_alfabetos": [
            {"idioma": "Abissal", "falantes": "Demônios, criaturas planares CM", "alfabeto": "Infernal"},
            {"idioma": "Anão", "falantes": "Anões", "alfabeto": "Anão"},
            {"idioma": "Aquan", "falantes": "Criaturas aquáticas", "alfabeto": "Élfico"},
            {"idioma": "Auran", "falantes": "Criaturas aéreas", "alfabeto": "Dracônico"},
            {"idioma": "Celestial", "falantes": "Criaturas planares Boas", "alfabeto": "Celestial"},
            {"idioma": "Comum", "falantes": "Humanos, halflings, meio-elfos, meio-orcs", "alfabeto": "Comum"},
            {"idioma": "Dracônico", "falantes": "Kobolds, trogloditas, povo-lagarto, dragões", "alfabeto": "Dracônico"},
            {"idioma": "Druídico", "falantes": "Druidas (apenas)", "alfabeto": "Druídico"},
            {"idioma": "Élfico", "falantes": "Elfos", "alfabeto": "Élfico"},
            {"idioma": "Gigante", "falantes": "Ettins, ogros, gigantes", "alfabeto": "Anão"},
            {"idioma": "Gnoll", "falantes": "Gnolls", "alfabeto": "Comum"},
            {"idioma": "Gnomo", "falantes": "Gnomos", "alfabeto": "Anão"},
            {"idioma": "Goblin", "falantes": "Goblins, hobgoblins, bugbears", "alfabeto": "Anão"},
            {"idioma": "Halfling", "falantes": "Halflings", "alfabeto": "Comum"},
            {"idioma": "Ígnan", "falantes": "Criaturas do fogo", "alfabeto": "Dracônico"},
            {"idioma": "Infernal", "falantes": "Diabos, criaturas planares LM", "alfabeto": "Infernal"},
            {"idioma": "Orc", "falantes": "Orcs", "alfabeto": "Anão"},
            {"idioma": "Silvestre", "falantes": "Dríades, fadas, entes", "alfabeto": "Élfico"},
            {"idioma": "Subterrâneo", "falantes": "Drow, ilitide", "alfabeto": "Élfico"},
            {"idioma": "Terran", "falantes": "Xorn e outras criaturas terrestres", "alfabeto": "Anão"},
        ],
    }


def _classes_por_pericia(classes_data: dict[str, Any]) -> dict[str, list[str]]:
    """Mapeia cada nome de perícia (incluindo os 10 Conhecimentos) às classes que a têm como perícia de classe."""
    mapa: dict[str, list[str]] = {}
    for cls in classes_data["classes"]:
        cid = cls["id"]
        for nome in cls["pericias_de_classe"]:
            mapa.setdefault(nome, []).append(cid)
    return mapa


def _pericia(
    nome: str,
    paginas_livro: str,
    atributo_chave: str | None,
    somente_treinado: bool,
    penalidade_armadura: str,
    classes_de_classe: list[str],
    resumo: str,
    usos_principais: list[str],
    *,
    acao: str,
    tentar_novamente: str,
    talento_afinidade: str | None = None,
    sinergias_concedidas: list[dict[str, Any]] | None = None,
    especializacoes: list[str] | None = None,
    observacao: str | None = None,
) -> dict[str, Any]:
    """Cria uma entrada normalizada de perícia."""
    return {
        "id": _slugify(nome),
        "nome": nome,
        "paginas_livro": paginas_livro,
        "atributo_chave": atributo_chave,
        "somente_treinado": somente_treinado,
        "permite_destreinado": not somente_treinado,
        "penalidade_armadura": penalidade_armadura,
        "tem_especializacoes": bool(especializacoes),
        "especializacoes": especializacoes or [],
        "classes_de_classe": classes_de_classe,
        "talento_afinidade": talento_afinidade,
        "sinergias_concedidas": sinergias_concedidas or [],
        "acao": acao,
        "tentar_novamente": tentar_novamente,
        "resumo": resumo,
        "usos_principais": usos_principais,
        "observacao": observacao,
    }


def construir_pericias() -> dict[str, Any]:
    """Constrói o documento completo dados/dnd35/pericias.json."""
    classes_data = json.loads(CAMINHO_CLASSES.read_text(encoding="utf-8"))
    mapa_classes = _classes_por_pericia(classes_data)
    classes_todos_conhecimentos = mapa_classes.get("Conhecimento (todos)", [])

    def cls_para(nome: str) -> list[str]:
        if nome.startswith("Conhecimento ("):
            combinadas = list(dict.fromkeys(mapa_classes.get(nome, []) + classes_todos_conhecimentos))
            # Mantém a ordem canônica das classes
            ordem = [c["id"] for c in classes_data["classes"]]
            return [cid for cid in ordem if cid in combinadas]
        return list(mapa_classes.get(nome, []))

    sinergias_lista = [
        _sinergia("blefar", "diplomacia"),
        _sinergia("blefar", "disfarces", "Quando vigiado e para interpretar outro indivíduo"),
        _sinergia("blefar", "intimidacao"),
        _sinergia("blefar", "prestidigitacao"),
        _sinergia("oficios", "avaliacao", "Relacionados aos objetos fabricados com aquela especialização"),
        _sinergia("decifrar_escrita", "usar_instrumento_magico", "Relacionado a pergaminhos"),
        _sinergia("arte_da_fuga", "usar_cordas", "Envolvendo amarras"),
        _sinergia("adestrar_animais", "cavalgar"),
        _sinergia("adestrar_animais", "empatia_com_a_natureza", "Habilidade de classe (druida/ranger)", tipo_destino="habilidade_classe"),
        _sinergia("saltar", "acrobacia"),
        _sinergia("conhecimento_arcano", "identificar_magia"),
        _sinergia("conhecimento_arquitetura_e_engenharia", "procurar", "Portas secretas e compartimentos similares"),
        _sinergia("conhecimento_masmorras", "sobrevivencia", "No subterrâneo"),
        _sinergia("conhecimento_geografia", "sobrevivencia", "Para não se perder ou evitar perigos"),
        _sinergia("conhecimento_historia", "conhecimento_de_bardo", "Habilidade de classe (bardo)", tipo_destino="habilidade_classe"),
        _sinergia("conhecimento_local", "obter_informacao"),
        _sinergia("conhecimento_natureza", "sobrevivencia", "Em terrenos naturais da superfície"),
        _sinergia("conhecimento_nobreza_e_realeza", "diplomacia"),
        _sinergia("conhecimento_religiao", "expulsar_ou_fascinar_mortos_vivos", "Habilidade de classe (clérigo/paladino)", tipo_destino="habilidade_classe"),
        _sinergia("conhecimento_planos", "sobrevivencia", "Em outros planos"),
        _sinergia("procurar", "sobrevivencia", "Para encontrar e seguir rastros"),
        _sinergia("sentir_motivacao", "diplomacia"),
        _sinergia("identificar_magia", "usar_instrumento_magico", "Relacionado a pergaminhos"),
        _sinergia("sobrevivencia", "conhecimento_natureza"),
        _sinergia("acrobacia", "equilibrio"),
        _sinergia("acrobacia", "saltar"),
        _sinergia("usar_instrumento_magico", "identificar_magia", "Para decifrar magias em pergaminhos"),
        _sinergia("usar_cordas", "escalar", "Envolvendo cordas"),
        _sinergia("usar_cordas", "arte_da_fuga", "Envolvendo cordas"),
    ]

    por_origem: dict[str, list[dict[str, Any]]] = {}
    for s in sinergias_lista:
        por_origem.setdefault(s["pericia_origem"], []).append(s)

    ramos_conhecimento = [
        ("Conhecimento (arcano)", "Mistérios antigos, tradições mágicas, símbolos arcanos, constructos, dragões e bestas mágicas."),
        ("Conhecimento (arquitetura e engenharia)", "Construções, aquedutos, pontes e fortificações."),
        ("Conhecimento (geografia)", "Terras, terrenos, climas e povos."),
        ("Conhecimento (história)", "Realeza, guerras, colônias, migrações e fundação de cidades."),
        ("Conhecimento (local)", "Lendas, personalidades, habitantes, leis, costumes, tradições e humanoides."),
        ("Conhecimento (masmorras)", "Aberrações, cavernas, limos e estudo de ambientes subterrâneos."),
        ("Conhecimento (natureza)", "Animais, fadas, gigantes, humanoides monstruosos, plantas, estações, clima e insetos."),
        ("Conhecimento (nobreza e realeza)", "Linhagens, heráldica, árvores genealógicas e personalidades."),
        ("Conhecimento (planos)", "Planos Interiores/Exteriores, Plano Astral, Etéreo, extra-planares e elementais."),
        ("Conhecimento (religião)", "Divindades, história mítica, tradições eclesiásticas, símbolos sagrados e mortos-vivos."),
    ]

    lista_pericias: list[dict[str, Any]] = [
        _pericia(
            "Abrir Fechaduras", "67", "destreza", True, "nenhuma", cls_para("Abrir Fechaduras"),
            "Arrombar cadeados, fechaduras de combinação e trancas usando instrumentos de ladrão (-2 sem kit; +2 obra-prima).",
            ["Fechadura muito simples (CD 20)", "Média (CD 25)", "Boa (CD 30)", "Incrível (CD 40)"],
            acao="Ação de rodada completa", tentar_novamente="Sim (pode escolher 20)",
            talento_afinidade="Dedos Lépidos",
        ),
        _pericia(
            "Acrobacia", "67", "destreza", True, "normal", cls_para("Acrobacia"),
            "Mergulhar, rolar, amortecer quedas e mover-se por áreas ameaçadas ou ocupadas sem provocar ataques de oportunidade. +5 graduações melhoram Lutar na Defensiva (+3 CA) e Defesa Total (+6 CA).",
            ["Reduzir queda em 3 m (CD 15)", "Passar por área ameaçada (CD 15)", "Atravessar quadrado ocupado (CD 25)", "Acrobacia acelerada (-10)"],
            acao="Parte da ação de movimento (reduzir queda é reação)", tentar_novamente="Não para atuação/queda",
            talento_afinidade="Acrobático",
            sinergias_concedidas=por_origem.get("acrobacia", []),
        ),
        _pericia(
            "Adestrar Animais", "67–69", "carisma", True, "nenhuma", cls_para("Adestrar Animais"),
            "Comandar, forçar, ensinar truques ou tarefas gerais e domesticar animais (e criaturas de Int 1–2 com +5 na CD).",
            ["Adestrar animal (CD 10)", "Forçar animal (CD 25)", "Ensinar truque/tarefa (CD 15 ou 20)", "Domesticar selvagem (CD 15 + DV)"],
            acao="Ação de movimento (adestrar), rodada completa (forçar) ou semanas (ensinar)", tentar_novamente="Sim, exceto domesticar",
            talento_afinidade="Afinidade com Animais",
            sinergias_concedidas=por_origem.get("adestrar_animais", []),
        ),
        _pericia(
            "Arte da Fuga", "69", "destreza", False, "normal", cls_para("Arte da Fuga"),
            "Escapar de cordas, redes, algemas, espaços apertados ou da manobra Agarrar.",
            ["Cordas (Usar Cordas + 10)", "Rede/constrição (CD 20)", "Algemas (CD 30; obra-prima CD 35)", "Escapar de Agarrar (resistido)"],
            acao="1 minuto (amarras/espaço apertado), rodada completa (rede) ou padrão (Agarrar)", tentar_novamente="Sim (pode escolher 20 sem oposição direta)",
            talento_afinidade="Ágil",
            sinergias_concedidas=por_origem.get("arte_da_fuga", []),
        ),
        _pericia(
            "Atuação", "69", "carisma", False, "nenhuma", cls_para("Atuação"),
            "Montar espetáculos artísticos para impressionar audiências, gerar renda ou atender requisitos da Música de Bardo.",
            ["Rotina (CD 10: 1d10 PC/dia)", "Agradável (CD 15: 1d10 PP/dia)", "Excelente (CD 20: 3d10 PP/dia)", "Memorável (CD 25: 1d6 PO/dia)", "Extraordinária (CD 30: 3d6 PO/dia)"],
            acao="Tarde a um dia inteiro (ou padrão para Música de Bardo)", tentar_novamente="Sim (+2 CD por fracasso diante da mesma audiência)",
            especializacoes=[
                "Dramaturgia", "Humor", "Dança", "Instrumentos de teclado", "Oratória",
                "Instrumentos de percussão", "Instrumentos de corda", "Instrumentos de sopro", "Canto",
            ],
        ),
        _pericia(
            "Avaliação", "70", "inteligencia", False, "nenhuma", cls_para("Avaliação"),
            "Estimar o valor de mercado de objetos comuns (CD 12) ou raros/exóticos (CD 15–20+).",
            ["Objetos comuns (CD 12)", "Itens raros ou exóticos (CD 15–20+)"],
            acao="1 minuto", tentar_novamente="Não para o mesmo objeto",
            talento_afinidade="Diligente",
        ),
        _pericia(
            "Blefar", "70–71", "carisma", False, "nenhuma", cls_para("Blefar"),
            "Enganar interlocutores, fintar em combate, criar distração para Esconder-se e trocar mensagens secretas (resistido por Sentir Motivação).",
            ["Enganar (resistido)", "Fintar em combate (ação padrão)", "Distração para Esconder-se", "Mensagens secretas (CD 15/20)"],
            acao="Rodada completa (social), padrão (fintar/distração) ou nenhuma (mensagem)", tentar_novamente="Varia (social gera suspeita; fintar é livre)",
            talento_afinidade="Persuasivo",
            sinergias_concedidas=por_origem.get("blefar", []),
        ),
        _pericia(
            "Cavalgar", "71", "destreza", False, "nenhuma", cls_para("Cavalgar"),
            "Controlar e executar manobras sobre montarias comuns ou de combate (-5 sem sela; +2 sela militar).",
            ["Guiar com joelhos / Permanecer na sela (CD 5)", "Combater em cavalo de guerra (CD 10)", "Cobertura / Amortecer queda / Saltar / Rápido (CD 15)", "Controlar em combate / Montar rápido (CD 20)"],
            acao="Livre, movimento ou nenhuma conforme a manobra", tentar_novamente="Sim",
            talento_afinidade="Afinidade com Animais",
        ),
        _pericia(
            "Concentração", "71–72", "constituicao", False, "nenhuma", cls_para("Concentração"),
            "Manter foco ao conjurar magias ou usar habilidades sob dano, clima adverso, movimento brusco ou conjurando na defensiva.",
            ["Dano sofrido (CD 10 + dano + nível magia)", "Movimento vigoroso/violento (CD 10/15/20 + nível)", "Agarrado/imobilizado (CD 20 + nível)", "Conjurar na defensiva (CD 15 + nível)"],
            acao="Nenhuma (reação/parte da ação)", tentar_novamente="Sim (não recupera magia já perdida)",
            talento_afinidade="Magias em Combate (+4 na defensiva/agarrado)",
        ),
    ]

    for nome_con, desc_con in ramos_conhecimento:
        pid = _slugify(nome_con)
        obs = (
            "Na Tabela 4–2 (p. 63) da edição PT-BR há troca de coluna com Conhecimento (local) para Druida; conforme o Capítulo 3 (p. 34), Conhecimento (natureza) é perícia de classe do Druida."
            if nome_con in {"Conhecimento (local)", "Conhecimento (natureza)"}
            else None
        )
        lista_pericias.append(
            _pericia(
                nome_con, "72–73", "inteligencia", True, "nenhuma", cls_para(nome_con),
                f"Estudo acadêmico: {desc_con}",
                ["Questão fácil (CD 10)", "Questão básica (CD 15)", "Questão difícil/esotérica (CD 20–30)", "Identificar monstros e vulnerabilidades (CD 10 + DV)"],
                acao="Nenhuma", tentar_novamente="Não",
                sinergias_concedidas=por_origem.get(pid, []),
                observacao=obs,
            )
        )

    lista_pericias.extend([
        _pericia(
            "Cura", "73", "sabedoria", False, "nenhuma", cls_para("Cura"),
            "Prestar primeiros socorros, cuidados prolongados, tratar ferimentos mágicos, venenos e doenças.",
            ["Primeiros socorros (CD 15)", "Cuidado prolongado (CD 15)", "Tratar veneno/doença (CD do efeito)"],
            acao="Padrão (primeiros socorros/veneno), 10 min (doença) ou 8 horas (prolongado)", tentar_novamente="Varia",
            talento_afinidade="Auto-Suficiente",
        ),
        _pericia(
            "Decifrar Escrita", "73", "inteligencia", True, "nenhuma", cls_para("Decifrar Escrita"),
            "Interpretar textos em idiomas desconhecidos, runas antigas ou mensagens arcaicas.",
            ["Mensagem simples (CD 20)", "Texto normal (CD 25)", "Texto arcaico/exótico (CD 30+)"],
            acao="1 minuto por página", tentar_novamente="Não",
            talento_afinidade="Diligente",
            sinergias_concedidas=por_origem.get("decifrar_escrita", []),
        ),
        _pericia(
            "Diplomacia", "73–74", "carisma", False, "nenhuma", cls_para("Diplomacia"),
            "Negociar acordos, usar etiqueta e melhorar atitude de PdMs (Hostil/Pouco Amistoso/Indiferente/Amistoso/Prestativo).",
            ["Alterar atitude de PdM", "Negociações resistidas", "Teste apressado (-10, rodada completa)"],
            acao="1 minuto (ou rodada completa com -10)", tentar_novamente="Não recomendado",
            talento_afinidade="Negociador",
        ),
        _pericia(
            "Disfarces", "74–75", "carisma", False, "nenhuma", cls_para("Disfarces"),
            "Alterar aparência física ou passar-se por outro indivíduo (+2 kit de disfarces; resistido por Observar).",
            ["Mudar aparência (até 10% altura/peso)", "Assumir identidade específica (bônus de observador +4 a +10)"],
            acao="1d3×10 minutos", tentar_novamente="Sim",
            talento_afinidade="Fraudulento",
        ),
        _pericia(
            "Equilíbrio", "75", "destreza", False, "normal", cls_para("Equilíbrio"),
            "Caminhar sobre superfícies estreitas ou irregulares; com 5+ graduações não fica surpreso ao se equilibrar.",
            ["17,5–30 cm / irregular correndo (CD 10)", "5–15 cm (CD 15)", "< 5 cm (CD 20)", "Movimento acelerado (-5)"],
            acao="Nenhuma (parte do movimento)", tentar_novamente="Sim (queda se falhar por 5+)",
            talento_afinidade="Ágil",
        ),
        _pericia(
            "Escalar", "75–76", "forca", False, "normal", cls_para("Escalar"),
            "Subir, descer ou atravessar muros, penhascos e cordas percorrendo 1/4 do deslocamento (+2 kit escalada).",
            ["Inclinação/corda com nós em muro (CD 0–5)", "Corda sem nós/árvore (CD 15)", "Parede de masmorra/rocha (CD 20–25)", "Escalada acelerada (-5)"],
            acao="Parte da ação de movimento", tentar_novamente="Sim (queda se falhar por 5+)",
            talento_afinidade="Atlético",
        ),
        _pericia(
            "Esconder-se", "76", "destreza", False, "normal", cls_para("Esconder-se"),
            "Ocultar-se com cobertura ou camuflagem (resistido por Observar). Sofre modificadores de tamanho (Pequeno +4).",
            ["Mover-se até metade do deslocamento (0)", "Até deslocamento normal (-5)", "Disparar de tocaia (-20)"],
            acao="Parte de movimento (ou movimento após disparo de tocaia)", tentar_novamente="Sim",
            talento_afinidade="Sorrateiro",
        ),
        _pericia(
            "Falar Idioma", "76–77", None, True, "nenhuma", cls_para("Falar Idioma"),
            "Cada graduação adquirida ensina a falar, ler e escrever um novo idioma (não exige teste).",
            ["Aprender novo idioma (1 ponto por idioma para classe; 2 para outra classe)"],
            acao="Inaplicável", tentar_novamente="Inaplicável",
        ),
        _pericia(
            "Falsificação", "77", "inteligencia", False, "nenhuma", cls_para("Falsificação"),
            "Criar ou detectar documentos e assinaturas falsos (exige alfabetização no idioma; resistido por Falsificação).",
            ["Documento genérico (+8)", "Assinatura (+4)", "Detectar falsificação (resistido)"],
            acao="1 minuto (simples) ou 1d4 min/página", tentar_novamente="Não após descoberto",
            talento_afinidade="Fraudulento",
        ),
        _pericia(
            "Furtividade", "77", "destreza", False, "normal", cls_para("Furtividade"),
            "Mover-se silenciosamente sem ser ouvido (resistido por Ouvir).",
            ["Até metade do deslocamento (0)", "Até deslocamento normal (-5)", "Ataque/corrida/Investida (-20)"],
            acao="Nenhuma (parte do movimento)", tentar_novamente="Sim",
            talento_afinidade="Sorrateiro",
        ),
        _pericia(
            "Identificar Magia", "77–78", "inteligencia", True, "nenhuma", cls_para("Identificar Magia"),
            "Identificar magias durante conjuração, efeitos ativos, escolas com Detectar Magia, poções e inscrições no grimório.",
            ["Identificar magia conjurada (CD 15 + nível)", "Aprender magia em grimório (CD 15 + nível)", "Identificar efeito ativo (CD 20 + nível)", "Identificar poção (CD 25)"],
            acao="Nenhuma (reação), 1 rodada (ler pergaminho), 1 min (poção) ou 8h (grimório)", tentar_novamente="Varia (1/dia ou após +1 graduação conforme tarefa)",
            talento_afinidade="Aptidão Mágica",
            sinergias_concedidas=por_origem.get("identificar_magia", []),
        ),
        _pericia(
            "Intimidação", "78", "carisma", False, "nenhuma", cls_para("Intimidação"),
            "Forçar cooperação temporária de PdMs ou desmoralizar oponentes em combate (+4/-4 por diferença de categoria de tamanho).",
            ["Alterar comportamento (resistido por 1d20 + nível/DV + SAB + bônus vs medo)", "Desmoralizar em combate (abalado por 1 rodada)"],
            acao="1 minuto (social) ou ação padrão (combate)", tentar_novamente="Não recomendado (social)",
            talento_afinidade="Persuasivo",
        ),
        _pericia(
            "Natação", "78–79", "forca", False, "dobro", cls_para("Natação"),
            "Flutuar, nadar e mergulhar (aplica o DOBRO da penalidade de armadura e penalidade de carga).",
            ["Águas tranquilas (CD 10)", "Águas agitadas (CD 15)", "Águas violentas (CD 20, sem escolher 10)", "Fadiga por hora (CD 20)"],
            acao="Movimento (1/4 deslocamento) ou rodada completa (1/2 deslocamento)", tentar_novamente="Sim (submerge se falhar por 5+)",
            talento_afinidade="Atlético",
        ),
        _pericia(
            "Observar", "79", "sabedoria", False, "nenhuma", cls_para("Observar"),
            "Detectar criaturas escondidas (resistido por Esconder-se), notar disfarces, perceber invisíveis (CD 20+) e fazer leitura labial (CD 15).",
            ["Detectar escondidos/disfarçados (resistido)", "Leitura labial (CD 15, 9 m)", "Penalidade de -1 a cada 3 m; -5 se distraído"],
            acao="Nenhuma (reflexo) ou 1 minuto (leitura labial)", tentar_novamente="Sim",
            talento_afinidade="Prontidão",
        ),
        _pericia(
            "Obter Informação", "79", "carisma", False, "nenhuma", cls_para("Obter Informação"),
            "Coletar rumores gerais (CD 10) ou informações específicas/mapas/contatos locais (CD 15–25+).",
            ["Rumores gerais (CD 10)", "Informação específica (CD 15–25+)"],
            acao="1d4+1 horas", tentar_novamente="Sim (pode levantar suspeitas)",
            talento_afinidade="Investigador",
        ),
        _pericia(
            "Ofícios", "79–81", "inteligencia", False, "nenhuma", cls_para("Ofícios"),
            "Fabricar itens, armas, armaduras, obras-primas e compostos alquímicos (exige ferramentas de artesão; -2 improvisadas, +2 obra-prima).",
            ["Fabricar item comum/arma/armadura (CD 5–20+)", "Fabricar obra-prima (CD 20)", "Reparar item (1/5 do preço)", "Sustento semanal (resultado/2 em PO)"],
            acao="1 dia ou 1 semana de trabalho", tentar_novamente="Sim (perde metade da matéria-prima se falhar por 5+)",
            sinergias_concedidas=por_origem.get("oficios", []),
            especializacoes=[
                "Alquimia", "Alvenaria", "Armadilharia", "Armeiro", "Armoraria",
                "Arquearia", "Caligrafia", "Carpintaria", "Cestaria", "Construção naval",
                "Curtição", "Encadernação", "Escultura", "Forjaria", "Lapidação",
                "Olaria", "Pintura", "Sapataria", "Serralheria", "Tecelagem",
            ],
        ),
        _pericia(
            "Operar Mecanismo", "81", "inteligencia", True, "nenhuma", cls_para("Operar Mecanismo"),
            "Desativar armadilhas (mágicas apenas por ladinos/encontrar armadilhas), sabotar mecanismos e emperrar fechaduras (-2 sem kit; +2 obra-prima).",
            ["Mecanismo simples (CD 10)", "Complicado (CD 15)", "Armadilha (CD 20–25)", "Armadilha mágica (CD 25 + nível magia)"],
            acao="1 rodada a 2d4 rodadas", tentar_novamente="Sim se falhar por 4 ou menos (dispara armadilha se falhar por 5+)",
            talento_afinidade="Dedos Lépidos",
        ),
        _pericia(
            "Ouvir", "81", "sabedoria", False, "nenhuma", cls_para("Ouvir"),
            "Escutar aproximação furtiva (resistido por Furtividade), diálogos (+5 porta, +15 pedra) e sons à distância (+1 CD por 3 m).",
            ["Batalha (CD -10)", "Pessoas falando (CD 0)", "Sussurrando (CD 15)", "Acordar dormindo (-10 no teste)"],
            acao="Nenhuma (reflexo) ou movimento (escutar ativamente)", tentar_novamente="Sim",
            talento_afinidade="Prontidão",
        ),
        _pericia(
            "Prestidigitação", "82", "destreza", True, "normal", cls_para("Prestidigitação"),
            "Furtar bolsos, esconder objetos/armas leves nas roupas e executar truques manuais (resistido por Observar ou Procurar).",
            ["Esconder moeda/pequeno truque (CD 10)", "Furtar objeto de pessoa (CD 20)", "Ação livre com -20"],
            acao="Ação padrão (ou livre com -20)", tentar_novamente="Sim (+10 CD contra o mesmo alvo)",
            talento_afinidade="Mãos Leves",
        ),
        _pericia(
            "Procurar", "82–83", "inteligencia", False, "nenhuma", cls_para("Procurar"),
            "Localizar portas secretas, compartimentos ocultos, pegadas e armadilhas (CD > 20 apenas ladinos ou anões em alvenaria).",
            ["Baú cheio de itens (CD 10)", "Porta secreta/armadilha simples (CD 20)", "Armadilha difícil/mágica (CD 21+/25+nível)", "Porta bem escondida (CD 30)"],
            acao="Ação de rodada completa por quadrado/volume de 1,5 m", tentar_novamente="Sim (pode escolher 20)",
            talento_afinidade="Investigador",
            sinergias_concedidas=por_origem.get("procurar", []),
        ),
        _pericia(
            "Profissão", "83", "sabedoria", True, "nenhuma", cls_para("Profissão"),
            "Exercer ocupação de serviços ou ofício técnico para ganhar metade do resultado do teste em PO por semana.",
            ["Rendimento semanal (resultado/2 em PO)", "Tarefas específicas da profissão"],
            acao="1 semana de trabalho (para renda)", tentar_novamente="Não para rendimento semanal",
            especializacoes=[
                "Barqueiro", "Bibliotecário", "Boticário", "Caçador", "Carregador",
                "Carroceiro", "Cavalariço", "Cervejeiro", "Cocheiro", "Cozinheiro",
                "Curtidor", "Engenheiro tático", "Escriba", "Estalajadeiro", "Fazendeiro",
                "Guia", "Herborista", "Lenhador", "Marinheiro", "Mineiro",
                "Moleiro", "Pastor", "Pescador", "Rancheiro", "Xilografista",
            ],
        ),
        _pericia(
            "Saltar", "83–84", "forca", False, "normal", cls_para("Saltar"),
            "Saltar em distância ou em altura (dobra CD sem 6 m de corrida; ajustado pelo deslocamento: -6 por -3 m abaixo de 9 m, +4 por +3 m acima).",
            ["Salto em distância", "Salto em altura", "Subir objeto na altura da cintura (CD 10)", "Descer reduzindo queda em 3 m (CD 15)"],
            acao="Nenhuma (parte do movimento)", tentar_novamente="Sim",
            talento_afinidade="Acrobático",
            sinergias_concedidas=por_origem.get("saltar", []),
        ),
        _pericia(
            "Sentir Motivação", "84", "sabedoria", False, "nenhuma", cls_para("Sentir Motivação"),
            "Detectar blefes (resistido), pressentir situações suspeitas (CD 20), perceber encantamentos (CD 25/15) e interceptar mensagens secretas.",
            ["Resistir a Blefar", "Impressão social (CD 20)", "Perceber encantamento/dominação (CD 25/15)"],
            acao="1 minuto (ou nenhuma como resistência a Blefar)", tentar_novamente="Não",
            talento_afinidade="Negociador",
            sinergias_concedidas=por_origem.get("sentir_motivacao", []),
        ),
        _pericia(
            "Sobrevivência", "84–85", "sabedoria", False, "nenhuma", cls_para("Sobrevivência"),
            "Obter comida/água na natureza, orientar-se (5+ graduações determinam o Norte), prever clima e seguir rastros (CD > 10 exige Rastrear/Ranger).",
            ["Sobreviver na natureza (CD 10)", "Resistir a clima/não se perder/prever clima (CD 15)", "Seguir rastros (CD variável)"],
            acao="Horas/dia inteiro ou rodada completa (encontrar rastros)", tentar_novamente="Varia (1/dia para sobrevivência; 1h/10 min para rastros)",
            talento_afinidade="Auto-Suficiente",
            sinergias_concedidas=por_origem.get("sobrevivencia", []),
        ),
        _pericia(
            "Usar Cordas", "85", "destreza", False, "nenhuma", cls_para("Usar Cordas"),
            "Dar nós firmes/deslizantes, prender arpéu, entrelaçar cordas e amarrar prisioneiros (+2 corda de seda; +10 ao resistir a Arte da Fuga).",
            ["Nó firme / Prender arpéu (CD 10+)", "Nó especial / Uma mão / Entrelaçar (CD 15)", "Amarrar criatura (resistido por Arte da Fuga)"],
            acao="Padrão (arpéu), rodada completa (nós), 1 min (amarrar) ou 5 min (entrelaçar)", tentar_novamente="Sim",
            talento_afinidade="Mãos Leves",
            sinergias_concedidas=por_origem.get("usar_cordas", []),
        ),
        _pericia(
            "Usar Instrumento Mágico", "85–86", "carisma", True, "nenhuma", cls_para("Usar Instrumento Mágico"),
            "Ativar pergaminhos, varinhas e itens mágicos simulando listas de magia, atributos, características de classe, raças ou tendências (não pode escolher 10 nem receber auxílio).",
            ["Usar varinha / Simular classe (CD 20)", "Usar pergaminho (CD 20 + NC)", "Ativar às cegas / Simular raça (CD 25)", "Decifrar inscrição (CD 25 + nível)", "Simular tendência (CD 30)"],
            acao="Nenhuma (parte da ativação) ou 1 min (decifrar)", tentar_novamente="Sim (resultado 1 bloqueia o item por 24h)",
            talento_afinidade="Aptidão Mágica",
            sinergias_concedidas=por_origem.get("usar_instrumento_magico", []),
        ),
    ])

    lista_pericias.sort(key=lambda item: item["nome"])

    return {
        "metadados": {
            "sistema": "Dungeons & Dragons 3.5",
            "edicao": "3.5 — Livro do Jogador (PT-BR)",
            "arquivo_fonte": "ref/3.5/3.5 - Perícias.pdf",
            "paginas_livro": "61–86",
            "total_paginas_pdf": 26,
            "versao_schema": 1,
            "idioma": "pt-BR",
        },
        "regras_gerais": _regras_gerais(sinergias_lista),
        "pericias": lista_pericias,
    }


def validar_pericias(dados: dict[str, Any]) -> None:
    """Valida integridade estrutural, regras de penalidade/sinergia e cruzamento com classes.json."""
    assert dados["metadados"]["sistema"] == "Dungeons & Dragons 3.5"
    assert dados["metadados"]["versao_schema"] == 1

    pericias = dados["pericias"]
    assert len(pericias) == 45, f"Esperadas 45 entradas (35 base + 10 Conhecimentos), obtido {len(pericias)}"
    por_id = {p["id"]: p for p in pericias}
    assert len(por_id) == len(pericias)

    # Penalidades de armadura
    com_pen_normal = {
        "acrobacia", "arte_da_fuga", "equilibrio", "escalar",
        "esconder_se", "furtividade", "prestidigitacao", "saltar",
    }
    for p in pericias:
        assert p["atributo_chave"] in ATRIBUTOS_VALIDOS
        assert p["penalidade_armadura"] in PENALIDADES_VALIDAS
        assert p["permite_destreinado"] == (not p["somente_treinado"])
        if p["id"] == "falar_idioma":
            assert p["atributo_chave"] is None
        else:
            assert p["atributo_chave"] is not None
        if p["id"] == "natacao":
            assert p["penalidade_armadura"] == "dobro"
        elif p["id"] in com_pen_normal:
            assert p["penalidade_armadura"] == "normal"
        else:
            assert p["penalidade_armadura"] == "nenhuma"

    # Cruzamento bidirecional com classes.json
    classes_data = json.loads(CAMINHO_CLASSES.read_text(encoding="utf-8"))
    por_nome = {p["nome"]: p for p in pericias}
    nomes_conhecimento = [p["nome"] for p in pericias if p["nome"].startswith("Conhecimento (")]
    assert len(nomes_conhecimento) == 10

    for cls in classes_data["classes"]:
        cid = cls["id"]
        for nome_cls in cls["pericias_de_classe"]:
            if nome_cls == "Conhecimento (todos)":
                for nc in nomes_conhecimento:
                    assert cid in por_nome[nc]["classes_de_classe"], f"{cid} ausente em {nc}"
            else:
                assert nome_cls in por_nome, f"Perícia '{nome_cls}' de {cid} ausente em pericias.json"
                assert cid in por_nome[nome_cls]["classes_de_classe"], f"{cid} ausente em {nome_cls}"

    # Sinergias
    sinergias = dados["regras_gerais"]["sinergias"]
    assert len(sinergias) == 29
    for s in sinergias:
        assert s["pericia_origem"] in por_id, f"Origem inválida: {s['pericia_origem']}"
        if s["tipo_destino"] == "pericia":
            assert s["pericia_destino"] in por_id, f"Destino inválido: {s['pericia_destino']}"
        assert s["graduacoes_minimas"] == 5
        assert s["bonus"] == 2

    # Idiomas
    assert len(dados["regras_gerais"]["idiomas_e_alfabetos"]) == 20


def main() -> None:
    """Gera `dados/dnd35/pericias.json`, recarrega do disco e valida."""
    dados = construir_pericias()
    CAMINHO_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    CAMINHO_SAIDA.write_text(
        json.dumps(dados, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    recarregado = json.loads(CAMINHO_SAIDA.read_text(encoding="utf-8"))
    validar_pericias(recarregado)
    print(f"OK — {CAMINHO_SAIDA.relative_to(RAIZ_PROJETO)} gerado e validado com sucesso!")
    print(
        f"Perícias: {len(recarregado['pericias'])} | "
        f"Sinergias: {len(recarregado['regras_gerais']['sinergias'])} | "
        f"Idiomas: {len(recarregado['regras_gerais']['idiomas_e_alfabetos'])}"
    )


if __name__ == "__main__":
    main()
