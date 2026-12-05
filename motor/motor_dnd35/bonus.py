"""Resolvedor modular de bônus tipados e regras de empilhamento do D&D 3.5."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

TIPOS_ACUMULAVEIS = frozenset(
    {
        "esquiva",
        "sem_tipo",
        "racial",
        "sinergia",
    }
)

TIPOS_NAO_ACUMULAVEIS = frozenset(
    {
        "armadura",
        "escudo",
        "armadura_natural",
        "deflexao",
        "melhoria",
        "moral",
        "sorte",
        "competencia",
        "sagrado",
        "profano",
        "intuitivo",
        "alquimico",
        "tamanho",
        "resistencia",
        "inerente",
    }
)


@dataclass(frozen=True)
class Modificador:
    """Representa um bônus ou penalidade rastreável por tipo e fonte."""

    valor: int
    tipo: str = "sem_tipo"
    fonte: str = ""
    condicao: str | None = None

    def __post_init__(self) -> None:
        tipo_norm = str(self.tipo or "sem_tipo").strip().lower() or "sem_tipo"
        fonte_norm = str(self.fonte or "").strip()
        cond_norm = str(self.condicao).strip() if self.condicao is not None else ""
        object.__setattr__(self, "valor", int(self.valor))
        object.__setattr__(self, "tipo", tipo_norm)
        object.__setattr__(self, "fonte", fonte_norm)
        object.__setattr__(self, "condicao", cond_norm or None)

    def to_dict(self) -> dict[str, Any]:
        """Serializa o modificador para dicionário JSON-compatível."""
        dados: dict[str, Any] = {
            "valor": self.valor,
            "tipo": self.tipo,
            "fonte": self.fonte,
        }
        if self.condicao is not None:
            dados["condicao"] = self.condicao
        return dados


def _converter_modificador(item: Modificador | dict[str, Any]) -> Modificador:
    """Converte dict ou Modificador para uma instância validada de Modificador."""
    if isinstance(item, Modificador):
        return item
    if isinstance(item, dict):
        if "valor" not in item:
            raise ValueError("Modificador em dicionário exige o campo 'valor'.")
        return Modificador(
            valor=int(item["valor"]),
            tipo=str(item.get("tipo") or "sem_tipo"),
            fonte=str(item.get("fonte") or ""),
            condicao=item.get("condicao"),
        )
    raise TypeError(f"Tipo inválido de modificador: {type(item).__name__}")


def _registrar_maior_ou_sobreposto(
    grupo: list[Modificador],
    escolher_min: bool = False,
) -> tuple[Modificador, list[Modificador]]:
    """Seleciona o modificador vencedor (maior bônus ou menor penalidade) e lista os sobrepostos."""
    if len(grupo) == 1:
        return grupo[0], []

    vencedor = min(grupo, key=lambda m: m.valor) if escolher_min else max(grupo, key=lambda m: m.valor)
    sobrepostos: list[Modificador] = []
    vencedor_marcado = False
    for mod in grupo:
        if not vencedor_marcado and mod is vencedor:
            vencedor_marcado = True
            continue
        sobrepostos.append(mod)
    return vencedor, sobrepostos


class AcumuladorBonus:
    """Acumulador modular que aplica as regras oficiais de empilhamento do D&D 3.5."""

    def __init__(self, modificadores: Iterable[Modificador | dict[str, Any]] | None = None) -> None:
        self._modificadores: list[Modificador] = []
        if modificadores is not None:
            for item in modificadores:
                self.adicionar_modificador(item)

    def adicionar(
        self,
        valor: int,
        tipo: str = "sem_tipo",
        fonte: str = "",
        condicao: str | None = None,
    ) -> AcumuladorBonus:
        """Adiciona um modificador numérico e retorna self para encadeamento."""
        self._modificadores.append(Modificador(valor=valor, tipo=tipo, fonte=fonte, condicao=condicao))
        return self

    def adicionar_modificador(self, mod: Modificador | dict[str, Any]) -> AcumuladorBonus:
        """Adiciona um Modificador (ou dicionário equivalente) e retorna self."""
        self._modificadores.append(_converter_modificador(mod))
        return self

    def resolver(self, base: int = 0) -> dict[str, Any]:
        """Resolve empilhamento e retorna total, ativos, sobrepostos e condicionais."""
        base_int = int(base)
        ativos: list[Modificador] = []
        sobrepostos: list[Modificador] = []
        condicionais: list[Modificador] = []

        # Agrupamentos auxiliares para aplicar empilhamento fora da ordem de inserção
        penalidades_por_chave: dict[tuple[str, str], list[Modificador]] = {}
        sem_tipo_por_fonte: dict[str, list[Modificador]] = {}
        circunstancia_por_fonte: dict[str, list[Modificador]] = {}
        nao_acumulaveis_por_tipo: dict[str, list[Modificador]] = {}

        for mod in self._modificadores:
            if mod.condicao is not None:
                condicionais.append(mod)
                continue
            if mod.valor == 0:
                continue

            if mod.valor < 0:
                if mod.fonte:
                    penalidades_por_chave.setdefault((mod.tipo, mod.fonte.lower()), []).append(mod)
                else:
                    ativos.append(mod)
                continue

            if mod.tipo == "sem_tipo":
                if mod.fonte:
                    sem_tipo_por_fonte.setdefault(mod.fonte.lower(), []).append(mod)
                else:
                    ativos.append(mod)
            elif mod.tipo in TIPOS_ACUMULAVEIS:
                ativos.append(mod)
            elif mod.tipo == "circunstancia":
                if mod.fonte:
                    circunstancia_por_fonte.setdefault(mod.fonte.lower(), []).append(mod)
                else:
                    ativos.append(mod)
            else:
                nao_acumulaveis_por_tipo.setdefault(mod.tipo, []).append(mod)

        for grupo in penalidades_por_chave.values():
            vencedor, perdidos = _registrar_maior_ou_sobreposto(grupo, escolher_min=True)
            ativos.append(vencedor)
            sobrepostos.extend(perdidos)

        for grupo in sem_tipo_por_fonte.values():
            vencedor, perdidos = _registrar_maior_ou_sobreposto(grupo, escolher_min=False)
            ativos.append(vencedor)
            sobrepostos.extend(perdidos)

        for grupo in circunstancia_por_fonte.values():
            vencedor, perdidos = _registrar_maior_ou_sobreposto(grupo, escolher_min=False)
            ativos.append(vencedor)
            sobrepostos.extend(perdidos)

        for grupo in nao_acumulaveis_por_tipo.values():
            vencedor, perdidos = _registrar_maior_ou_sobreposto(grupo, escolher_min=False)
            ativos.append(vencedor)
            sobrepostos.extend(perdidos)

        bonus_total = sum(m.valor for m in ativos)
        return {
            "base": base_int,
            "bonus_total": bonus_total,
            "total": base_int + bonus_total,
            "ativos": [m.to_dict() for m in ativos],
            "sobrepostos": [m.to_dict() for m in sobrepostos],
            "condicionais": [m.to_dict() for m in condicionais],
        }


def resolver_bonus(
    modificadores: Iterable[Modificador | dict[str, Any]],
    base: int = 0,
) -> dict[str, Any]:
    """Função utilitária que resolve diretamente uma coleção de modificadores."""
    return AcumuladorBonus(modificadores).resolver(base=base)
