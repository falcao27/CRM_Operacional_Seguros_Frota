from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from ..database import get_db
from ..models import Apolice, Cotacao, Movimentacao, Parcela, Seguradora
from ..services.renovacao import (
    JANELA_30,
    JANELA_60,
    dias_para_vencer,
    fase_renovacao,
    renovacao_em_aberto,
)

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


def _brl(v: Decimal | float) -> str:
    s = f"{float(v):,.2f}"
    return "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")


def _status_manha(pct: float, agora: datetime) -> dict:
    if pct >= 80:
        return {"label": "No ritmo", "tom": "ok", "detalhe": "Carteira do dia praticamente trabalhada"}
    if agora.hour < 12 or pct >= 40:
        return {"label": "Acompanhar", "tom": "atencao", "detalhe": "Leitura do SLA operacional do dia"}
    return {"label": "Crítico", "tom": "critico", "detalhe": "Execução abaixo do esperado para o horário"}


@router.get("/frota")
def dashboard_frota(ramo: str = "Frota", db: Session = Depends(get_db)):
    hoje = date.today()
    agora = datetime.now()

    apolices = db.scalars(
        select(Apolice)
        .where(func.lower(Apolice.ramo) == ramo.lower())
        .options(selectinload(Apolice.cliente), selectinload(Apolice.seguradora))
    ).all()
    abertas = [a for a in apolices if renovacao_em_aberto(a)]

    # ---------- janelas de renovação ----------
    carteira = []
    for a in abertas:
        dias = dias_para_vencer(a, hoje)
        if dias is None or dias < 0 or dias > JANELA_60:
            continue
        carteira.append((dias, a))
    carteira.sort(key=lambda x: x[0])

    renovacoes_mes = sum(
        1 for a in abertas if a.fim_vigencia and a.fim_vigencia.year == hoje.year and a.fim_vigencia.month == hoje.month
    )
    janela_30 = [a for d, a in carteira if d <= JANELA_30]
    janela_60 = [a for d, a in carteira if d > JANELA_30]
    gerencia = [a for d, a in carteira if fase_renovacao(d) == "Gerência"]

    # ---------- execução do dia ----------
    ids_carteira = [a.id for _, a in carteira]
    trabalhadas_ids: set[int] = set()
    if ids_carteira:
        inicio_dia = datetime.combine(hoje, datetime.min.time())
        trabalhadas_ids = set(
            db.scalars(
                select(Movimentacao.apolice_id)
                .where(Movimentacao.apolice_id.in_(ids_carteira), Movimentacao.data_hora >= inicio_dia)
                .distinct()
            ).all()
        )
    total_carteira = len(carteira)
    trabalhadas = len(trabalhadas_ids)
    execucao_pct = round(trabalhadas / total_carteira * 100) if total_carteira else 100
    pendentes = [(d, a) for d, a in carteira if a.id not in trabalhadas_ids]

    def item(d: int, a: Apolice) -> dict:
        return {
            "apolice_id": a.id,
            "cliente_id": a.cliente_id,
            "cliente": a.cliente.nome if a.cliente else "",
            "apolice": a.numero,
            "seguradora": a.seguradora.nome if a.seguradora else "",
            "vencimento": a.fim_vigencia.isoformat() if a.fim_vigencia else None,
            "dias": d,
            "fase": fase_renovacao(d),
            "status_renovacao": a.status_renovacao,
            "trabalhada_hoje": a.id in trabalhadas_ids,
        }

    # ---------- ranking de competitividade ----------
    respostas = db.execute(
        select(Seguradora.nome, func.avg(Cotacao.valor), func.count(Cotacao.id))
        .join(Seguradora, Seguradora.id == Cotacao.seguradora_id)
        .join(Apolice, Apolice.id == Cotacao.apolice_id)
        .where(Cotacao.status == "respondida", Cotacao.valor.is_not(None), func.lower(Apolice.ramo) == ramo.lower())
        .group_by(Seguradora.nome)
        .order_by(func.avg(Cotacao.valor))
    ).all()
    ranking = [
        {"posicao": i + 1, "seguradora": nome, "media": float(media or 0), "respostas": qtd}
        for i, (nome, media, qtd) in enumerate(respostas)
    ]

    # ---------- recusas por seguradora ----------
    cotacoes = db.execute(
        select(Seguradora.nome, Cotacao.status, Cotacao.motivo_recusa)
        .join(Seguradora, Seguradora.id == Cotacao.seguradora_id)
        .join(Apolice, Apolice.id == Cotacao.apolice_id)
        .where(func.lower(Apolice.ramo) == ramo.lower())
    ).all()
    por_seg: dict[str, dict] = defaultdict(lambda: {"cotacoes": 0, "recusas": 0, "motivos": Counter()})
    for nome, status, motivo in cotacoes:
        por_seg[nome]["cotacoes"] += 1
        if status == "recusada":
            por_seg[nome]["recusas"] += 1
            por_seg[nome]["motivos"][motivo or "Sem motivo informado"] += 1
    recusas = sorted(
        (
            {
                "seguradora": nome,
                "recusas": v["recusas"],
                "cotacoes": v["cotacoes"],
                "taxa": round(v["recusas"] / v["cotacoes"] * 100) if v["cotacoes"] else 0,
                "principal_motivo": v["motivos"].most_common(1)[0][0] if v["motivos"] else None,
            }
            for nome, v in por_seg.items()
            if v["recusas"]
        ),
        key=lambda r: (-r["recusas"], -r["taxa"]),
    )

    # ---------- parcelas ----------
    parcelas = db.scalars(
        select(Parcela)
        .join(Apolice, Apolice.id == Parcela.apolice_id)
        .where(func.lower(Apolice.ramo) == ramo.lower())
        .options(selectinload(Parcela.apolice).selectinload(Apolice.cliente), selectinload(Parcela.apolice).selectinload(Apolice.seguradora))
    ).all()
    limite_a_vencer = hoje + timedelta(days=30)
    p_pend = [p for p in parcelas if not p.data_pagamento and p.vencimento < hoje]
    p_dia = [p for p in parcelas if p.data_pagamento]
    p_vencer = [p for p in parcelas if not p.data_pagamento and hoje <= p.vencimento <= limite_a_vencer]

    def soma(lst):
        return float(sum((p.valor or 0) for p in lst))

    def parcela_item(p: Parcela) -> dict:
        return {
            "id": p.id,
            "cliente_id": p.apolice.cliente_id,
            "cliente": p.apolice.cliente.nome if p.apolice.cliente else "",
            "seguradora": p.apolice.seguradora.nome if p.apolice.seguradora else "",
            "apolice": p.apolice.numero,
            "parcela": p.numero,
            "vencimento": p.vencimento.isoformat(),
            "valor": float(p.valor or 0),
            "dias": (p.vencimento - hoje).days,
        }

    parcelas_resumo = {
        "pendentes": {"quantidade": len(p_pend), "valor": soma(p_pend)},
        "em_dia": {"quantidade": len(p_dia), "valor": soma(p_dia)},
        "a_vencer": {"quantidade": len(p_vencer), "valor": soma(p_vencer)},
        "lista_pendentes": [parcela_item(p) for p in sorted(p_pend, key=lambda p: p.vencimento)][:6],
        "lista_a_vencer": [parcela_item(p) for p in sorted(p_vencer, key=lambda p: p.vencimento)][:6],
    }
    total_parc = len(p_pend) + len(p_dia)
    adimplencia = round(len(p_dia) / total_parc * 100) if total_parc else 100

    seguradoras_cadastradas = db.scalar(select(func.count(Seguradora.id)).where(Seguradora.ativo.is_(True))) or 0
    status_manha = _status_manha(execucao_pct, agora)

    # ---------- leitura executiva ----------
    leitura: list[dict] = []
    if gerencia:
        nomes = ", ".join(a.cliente.nome for a in gerencia[:3] if a.cliente)
        leitura.append({"tom": "critico", "titulo": "Escalonamento",
                        "texto": f"{len(gerencia)} renovação(ões) a até 5 dias do vencimento exigem atuação da gerência: {nomes}."})
    if total_carteira:
        leitura.append({
            "tom": "ok" if execucao_pct >= 80 else "atencao" if execucao_pct >= 40 else "critico",
            "titulo": "Execução",
            "texto": f"{trabalhadas} de {total_carteira} renovações ativas tiveram movimentação hoje ({execucao_pct}%). "
                     f"{len(pendentes)} seguem sem registro.",
        })
    leitura.append({"tom": "neutro", "titulo": "Funil",
                    "texto": f"{len(janela_30)} cliente(s) na fase curta (até 30 dias) e {len(janela_60)} em início de cotação (31 a 60 dias). "
                             f"{renovacoes_mes} vencimento(s) no mês corrente."})
    if ranking:
        melhor = ranking[0]
        leitura.append({"tom": "ok", "titulo": "Competitividade",
                        "texto": f"{melhor['seguradora']} lidera com menor valor médio ({_brl(melhor['media'])}) entre {len(ranking)} seguradora(s) que responderam."})
    if recusas:
        r = recusas[0]
        motivo = f" Motivo mais comum: {r['principal_motivo']}." if r["principal_motivo"] else ""
        leitura.append({"tom": "atencao", "titulo": "Recusas",
                        "texto": f"{r['seguradora']} concentra {r['recusas']} recusa(s) ({r['taxa']}% das cotações enviadas).{motivo}"})
    if p_pend:
        leitura.append({"tom": "critico", "titulo": "Cobrança",
                        "texto": f"{len(p_pend)} parcela(s) em atraso somando {_brl(soma(p_pend))}. Adimplência da carteira em {adimplencia}%."})
    elif parcelas:
        leitura.append({"tom": "ok", "titulo": "Cobrança",
                        "texto": f"Nenhuma parcela em atraso. {len(p_vencer)} parcela(s) vencem nos próximos 30 dias ({_brl(soma(p_vencer))})."})

    return {
        "gerado_em": agora.isoformat(timespec="seconds"),
        "kpis": {
            "renovacoes_mes": renovacoes_mes,
            "janela_60": len(janela_60),
            "janela_30": len(janela_30),
            "gerencia": len(gerencia),
            "execucao_pct": execucao_pct,
            "trabalhadas": trabalhadas,
            "carteira_ativa": total_carteira,
            "pendentes_hoje": len(pendentes),
            "status_manha": status_manha,
            "seguradoras": seguradoras_cadastradas,
        },
        "proximas_renovacoes": [item(d, a) for d, a in carteira],
        "pendencias": [item(d, a) for d, a in pendentes],
        "ranking": ranking,
        "recusas": recusas,
        "parcelas": {**parcelas_resumo, "adimplencia": adimplencia},
        "leitura_executiva": leitura,
    }
