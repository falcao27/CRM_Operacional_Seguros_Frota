"""Regras de negócio de renovação do ramo Frota."""

from __future__ import annotations

import unicodedata
from datetime import date

from ..models import Apolice

# Janelas operacionais (dias até o fim da vigência)
JANELA_GERENCIA = 5   # 0..5 dias  -> escalado para a gerência
JANELA_30 = 30        # 0..30 dias -> cotação 30 dias (fase curta)
JANELA_60 = 60        # 31..60     -> cotação 60 dias (início de cotação)

STATUS_RENOV_ENCERRADOS = {
    "RENOVADA", "RENOVADO", "PERDIDA", "PERDIDO", "NAO RENOVADA", "NAO RENOVADO",
    "CANCELADA", "CANCELADO", "ENCERRADA", "ENCERRADO",
}


def normalizar(texto: str | None) -> str:
    if not texto:
        return ""
    sem_acento = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return " ".join(sem_acento.upper().split())


def dias_para_vencer(apolice: Apolice, hoje: date | None = None) -> int | None:
    if not apolice.fim_vigencia:
        return None
    return (apolice.fim_vigencia - (hoje or date.today())).days


def status_apolice(apolice: Apolice, hoje: date | None = None) -> str:
    hoje = hoje or date.today()
    if apolice.cancelada:
        return "Cancelada"
    if apolice.fim_vigencia and apolice.fim_vigencia < hoje:
        return "Vencida"
    if apolice.inicio_vigencia and apolice.inicio_vigencia > hoje:
        return "Futura"
    return "Ativa"


def renovacao_em_aberto(apolice: Apolice) -> bool:
    return not apolice.cancelada and normalizar(apolice.status_renovacao) not in STATUS_RENOV_ENCERRADOS


def fase_renovacao(dias: int | None) -> str | None:
    if dias is None or dias < 0:
        return None
    if dias <= JANELA_GERENCIA:
        return "Gerência"
    if dias <= JANELA_30:
        return "Cotação 30 dias"
    if dias <= JANELA_60:
        return "Cotação 60 dias"
    return None
