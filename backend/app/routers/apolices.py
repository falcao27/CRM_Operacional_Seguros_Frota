from __future__ import annotations

from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..database import get_db
from ..models import Apolice, ApoliceCorretora, Cliente, Cotacao, Endosso, Movimentacao, Parcela, Seguradora
from ..schemas import (
    ApoliceCorretoraOut,
    ApoliceIn,
    ApoliceOut,
    EndossoIn,
    EndossoOut,
    MovimentacaoIn,
    MovimentacaoOut,
)
from ..services.renovacao import status_apolice

router = APIRouter(prefix="/api", tags=["apolices"])


def serializar_apolice(a: Apolice) -> ApoliceOut:
    movimento = sum((e.itens_incluidos or 0) - (e.itens_excluidos or 0) for e in a.endossos)
    return ApoliceOut(
        id=a.id,
        cliente_id=a.cliente_id,
        seguradora_id=a.seguradora_id,
        seguradora_nome=a.seguradora.nome if a.seguradora else "",
        ramo=a.ramo,
        numero=a.numero,
        inicio_vigencia=a.inicio_vigencia,
        fim_vigencia=a.fim_vigencia,
        qtde_itens=a.qtde_itens or 0,
        itens_atuais=(a.qtde_itens or 0) + movimento,
        premio_total=a.premio_total or Decimal(0),
        premio_liquido=a.premio_liquido or Decimal(0),
        observacoes=a.observacoes,
        cancelada=a.cancelada,
        status=status_apolice(a),
        data_60=a.data_60,
        status_60=a.status_60,
        data_30=a.data_30,
        status_30=a.status_30,
        status_renovacao=a.status_renovacao,
        total_endossos=len(a.endossos),
        corretoras=[
            ApoliceCorretoraOut(
                id=ac.id,
                corretora_id=ac.corretora_id,
                corretora_nome=ac.corretora.nome if ac.corretora else None,
                comissao_percentual=ac.comissao_percentual or 0,
                comissao_valor=ac.comissao_valor or 0,
                principal=ac.principal,
            )
            for ac in sorted(a.corretoras, key=lambda x: not x.principal)
        ],
    )


def _apolice_ou_404(db: Session, apolice_id: int) -> Apolice:
    a = db.get(Apolice, apolice_id)
    if not a:
        raise HTTPException(404, "Apólice não encontrada.")
    return a


def _registrar(db: Session, apolice: Apolice, tipo: str, descricao: str) -> None:
    db.add(Movimentacao(apolice=apolice, tipo=tipo, descricao=descricao, usuario="sistema"))


@router.get("/clientes/{cliente_id}/apolices", response_model=list[ApoliceOut])
def listar_apolices_cliente(cliente_id: int, db: Session = Depends(get_db)):
    apolices = db.scalars(
        select(Apolice)
        .where(Apolice.cliente_id == cliente_id)
        .options(
            selectinload(Apolice.seguradora),
            selectinload(Apolice.endossos),
            selectinload(Apolice.corretoras).selectinload(ApoliceCorretora.corretora),
        )
        .order_by(Apolice.fim_vigencia.desc())
    ).all()
    ordem = {"Ativa": 0, "Futura": 1, "Vencida": 2, "Cancelada": 3}
    return sorted((serializar_apolice(a) for a in apolices), key=lambda x: ordem.get(x.status, 9))


@router.get("/apolices/{apolice_id}", response_model=ApoliceOut)
def obter_apolice(apolice_id: int, db: Session = Depends(get_db)):
    return serializar_apolice(_apolice_ou_404(db, apolice_id))


def _validar(db: Session, dados: ApoliceIn, ignorar_id: int | None = None) -> None:
    if not db.get(Seguradora, dados.seguradora_id):
        raise HTTPException(422, "Seguradora inválida.")
    if dados.fim_vigencia < dados.inicio_vigencia:
        raise HTTPException(422, "Fim da vigência deve ser posterior ao início.")
    if not dados.numero.strip():
        raise HTTPException(422, "Informe o número da apólice.")
    dup = db.scalar(
        select(Apolice).where(Apolice.seguradora_id == dados.seguradora_id, Apolice.numero == dados.numero.strip())
    )
    if dup and dup.id != ignorar_id:
        raise HTTPException(409, "Já existe essa apólice para a seguradora informada.")
    ids = [c.corretora_id for c in dados.corretoras]
    if len(ids) != len(set(ids)):
        raise HTTPException(422, "Corretora repetida na apólice.")


def _aplicar(a: Apolice, dados: ApoliceIn) -> None:
    for campo in (
        "seguradora_id", "ramo", "inicio_vigencia", "fim_vigencia", "qtde_itens",
        "premio_total", "premio_liquido", "observacoes", "cancelada", "status_renovacao",
    ):
        setattr(a, campo, getattr(dados, campo))
    a.numero = dados.numero.strip()
    a.corretoras.clear()
    tem_principal = any(c.principal for c in dados.corretoras)
    for i, c in enumerate(dados.corretoras):
        valor = c.comissao_valor
        if c.comissao_percentual and not valor:
            valor = (Decimal(dados.premio_liquido) * Decimal(c.comissao_percentual) / 100).quantize(Decimal("0.01"))
        a.corretoras.append(
            ApoliceCorretora(
                corretora_id=c.corretora_id,
                comissao_percentual=c.comissao_percentual,
                comissao_valor=valor,
                principal=c.principal or (not tem_principal and i == 0),
            )
        )


@router.post("/clientes/{cliente_id}/apolices", response_model=ApoliceOut, status_code=201)
def criar_apolice(cliente_id: int, dados: ApoliceIn, db: Session = Depends(get_db)):
    if not db.get(Cliente, cliente_id):
        raise HTTPException(404, "Cliente não encontrado.")
    _validar(db, dados)
    a = Apolice(cliente_id=cliente_id)
    db.add(a)
    _aplicar(a, dados)
    _registrar(db, a, "Cadastro", "Apólice cadastrada")
    db.commit()
    db.refresh(a)
    return serializar_apolice(a)


@router.put("/apolices/{apolice_id}", response_model=ApoliceOut)
def atualizar_apolice(apolice_id: int, dados: ApoliceIn, db: Session = Depends(get_db)):
    a = _apolice_ou_404(db, apolice_id)
    _validar(db, dados, ignorar_id=a.id)
    _aplicar(a, dados)
    db.flush()
    _registrar(db, a, "Atualização", "Dados da apólice atualizados")
    db.commit()
    db.refresh(a)
    return serializar_apolice(a)


@router.delete("/apolices/{apolice_id}", status_code=204)
def excluir_apolice(apolice_id: int, db: Session = Depends(get_db)):
    db.delete(_apolice_ou_404(db, apolice_id))
    db.commit()


# ---------------- Endossos ----------------
@router.get("/apolices/{apolice_id}/endossos", response_model=list[EndossoOut])
def listar_endossos(apolice_id: int, db: Session = Depends(get_db)):
    return _apolice_ou_404(db, apolice_id).endossos


@router.post("/apolices/{apolice_id}/endossos", response_model=EndossoOut, status_code=201)
def criar_endosso(apolice_id: int, dados: EndossoIn, db: Session = Depends(get_db)):
    a = _apolice_ou_404(db, apolice_id)
    e = Endosso(apolice=a, **dados.model_dump())
    db.add(e)
    _registrar(db, a, "Endosso", f"Endosso {dados.numero or 'sem número'} lançado")
    db.commit()
    db.refresh(e)
    return e


@router.put("/endossos/{endosso_id}", response_model=EndossoOut)
def atualizar_endosso(endosso_id: int, dados: EndossoIn, db: Session = Depends(get_db)):
    e = db.get(Endosso, endosso_id)
    if not e:
        raise HTTPException(404, "Endosso não encontrado.")
    for k, v in dados.model_dump().items():
        setattr(e, k, v)
    db.commit()
    db.refresh(e)
    return e


@router.delete("/endossos/{endosso_id}", status_code=204)
def excluir_endosso(endosso_id: int, db: Session = Depends(get_db)):
    e = db.get(Endosso, endosso_id)
    if not e:
        raise HTTPException(404, "Endosso não encontrado.")
    db.delete(e)
    db.commit()


# ---------------- Movimentações (execução do dia) ----------------
@router.post("/apolices/{apolice_id}/movimentacoes", response_model=MovimentacaoOut, status_code=201)
def registrar_movimentacao(apolice_id: int, dados: MovimentacaoIn, db: Session = Depends(get_db)):
    a = _apolice_ou_404(db, apolice_id)
    m = Movimentacao(apolice=a, **dados.model_dump())
    db.add(m)
    db.commit()
    db.refresh(m)
    return m


@router.get("/apolices/{apolice_id}/movimentacoes", response_model=list[MovimentacaoOut])
def listar_movimentacoes(apolice_id: int, db: Session = Depends(get_db)):
    return db.scalars(
        select(Movimentacao).where(Movimentacao.apolice_id == apolice_id).order_by(Movimentacao.data_hora.desc())
    ).all()


# ---------------- Parcelas ----------------
class ParcelaIn(BaseModel):
    numero: int
    vencimento: date
    valor: Decimal
    data_pagamento: date | None = None


class ParcelaOut(ParcelaIn):
    id: int
    apolice_id: int
    model_config = {"from_attributes": True}


@router.get("/apolices/{apolice_id}/parcelas", response_model=list[ParcelaOut])
def listar_parcelas(apolice_id: int, db: Session = Depends(get_db)):
    return _apolice_ou_404(db, apolice_id).parcelas


@router.post("/apolices/{apolice_id}/parcelas", response_model=ParcelaOut, status_code=201)
def criar_parcela(apolice_id: int, dados: ParcelaIn, db: Session = Depends(get_db)):
    a = _apolice_ou_404(db, apolice_id)
    p = Parcela(apolice=a, **dados.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@router.put("/parcelas/{parcela_id}", response_model=ParcelaOut)
def atualizar_parcela(parcela_id: int, dados: ParcelaIn, db: Session = Depends(get_db)):
    p = db.get(Parcela, parcela_id)
    if not p:
        raise HTTPException(404, "Parcela não encontrada.")
    for k, v in dados.model_dump().items():
        setattr(p, k, v)
    db.commit()
    db.refresh(p)
    return p


# ---------------- Cotações (ranking / recusas) ----------------
class CotacaoIn(BaseModel):
    seguradora_id: int
    status: str = "pendente"
    valor: Decimal | None = None
    motivo_recusa: str | None = None
    data: date | None = None


@router.post("/apolices/{apolice_id}/cotacoes", status_code=201)
def criar_cotacao(apolice_id: int, dados: CotacaoIn, db: Session = Depends(get_db)):
    a = _apolice_ou_404(db, apolice_id)
    if dados.status not in ("pendente", "respondida", "recusada"):
        raise HTTPException(422, "Status deve ser pendente, respondida ou recusada.")
    c = Cotacao(apolice=a, **dados.model_dump(exclude_none=True))
    db.add(c)
    _registrar(db, a, "Cotação", f"Cotação {dados.status}")
    db.commit()
    return {"id": c.id}
