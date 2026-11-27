from __future__ import annotations

from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from ..database import get_db
from ..models import Apolice, ApoliceCorretora, Cliente, Contato, Endosso, Telefone
from ..schemas import (
    ClienteIn,
    ClienteListItem,
    ClienteListResponse,
    ClienteOut,
    ClientesKpis,
    ContatoIn,
    ContatoOut,
    ContatoResumo,
)
from ..services.importador import formatar_documento
from ..services.renovacao import JANELA_30, renovacao_em_aberto

router = APIRouter(prefix="/api", tags=["clientes"])


def _ordenar_contatos(contatos: list[Contato]) -> list[Contato]:
    """Ordenação inteligente: principal > faturamento > com telefone > nome."""
    return sorted(
        contatos,
        key=lambda c: (
            not c.principal,
            (c.tipo or "").lower() != "faturamento",
            not c.telefones,
            (c.nome or "").lower(),
        ),
    )


def _telefone_principal(contato: Contato) -> str | None:
    if not contato.telefones:
        return None
    tel = sorted(contato.telefones, key=lambda t: not t.principal)[0]
    return tel.numero


@router.get("/clientes", response_model=ClienteListResponse)
def listar_clientes(
    busca: str | None = None,
    seguradora_id: int | None = None,
    ramo: str | None = None,
    corretora_id: int | None = None,
    incluir_inativos: bool = False,
    ordem: str = Query("nome", pattern="^(nome|contato|apolices|vencimento)$"),
    direcao: str = Query("asc", pattern="^(asc|desc)$"),
    pagina: int = Query(1, ge=1),
    por_pagina: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    hoje = date.today()
    stmt = select(Cliente).options(
        selectinload(Cliente.contatos).selectinload(Contato.telefones),
        selectinload(Cliente.apolices),
    )
    if not incluir_inativos:
        stmt = stmt.where(Cliente.ativo.is_(True))
    if busca:
        termo = f"%{busca.strip()}%"
        digitos = "".join(ch for ch in busca if ch.isdigit())
        conds = [
            Cliente.nome.ilike(termo),
            Cliente.fantasia.ilike(termo),
            Cliente.cpf_cnpj.ilike(termo),
            Cliente.email.ilike(termo),
            Cliente.contatos.any(or_(Contato.nome.ilike(termo), Contato.email.ilike(termo))),
            Cliente.apolices.any(Apolice.numero.ilike(termo)),
        ]
        if len(digitos) >= 3:
            conds.append(
                func.replace(func.replace(func.replace(Cliente.cpf_cnpj, ".", ""), "/", ""), "-", "").ilike(
                    f"%{digitos}%"
                )
            )
        stmt = stmt.where(or_(*conds))
    if seguradora_id:
        stmt = stmt.where(Cliente.apolices.any(Apolice.seguradora_id == seguradora_id))
    if ramo:
        stmt = stmt.where(
            or_(Cliente.apolices.any(Apolice.ramo == ramo), Cliente.setores.ilike(f"%{ramo}%"))
        )
    if corretora_id:
        stmt = stmt.where(
            Cliente.apolices.any(Apolice.corretoras.any(ApoliceCorretora.corretora_id == corretora_id))
        )

    clientes = db.scalars(stmt).unique().all()

    itens: list[ClienteListItem] = []
    for c in clientes:
        contatos = _ordenar_contatos(c.contatos)
        fat = next((x for x in contatos if (x.tipo or "").lower() == "faturamento"), contatos[0] if contatos else None)
        ramos = []
        for r in [s.strip() for s in (c.setores or "").split(",") if s.strip()] + [a.ramo for a in c.apolices]:
            nome_ramo = r[:1].upper() + r[1:]
            if nome_ramo not in ramos:
                ramos.append(nome_ramo)
        vencimentos = [
            a.fim_vigencia for a in c.apolices
            if a.fim_vigencia and a.fim_vigencia >= hoje and not a.cancelada
        ]
        itens.append(
            ClienteListItem(
                id=c.id,
                nome=c.nome,
                fantasia=c.fantasia,
                cpf_cnpj=c.cpf_cnpj,
                ramos=ramos,
                contato_faturamento=ContatoResumo(
                    nome=fat.nome if fat else None, telefone=_telefone_principal(fat) if fat else None
                ),
                total_apolices=len(c.apolices),
                proximo_vencimento=min(vencimentos) if vencimentos else None,
                ativo=c.ativo,
            )
        )

    chave = {
        "nome": lambda i: i.nome.lower(),
        "contato": lambda i: (i.contato_faturamento.nome or "~").lower(),
        "apolices": lambda i: i.total_apolices,
        "vencimento": lambda i: i.proximo_vencimento or date.max,
    }[ordem]
    itens.sort(key=chave, reverse=direcao == "desc")
    total = len(itens)
    inicio = (pagina - 1) * por_pagina
    return ClienteListResponse(items=itens[inicio:inicio + por_pagina], total=total, kpis=_kpis(db, hoje))


def _kpis(db: Session, hoje: date) -> ClientesKpis:
    apolices = db.scalars(select(Apolice)).all()
    proximos = [
        a for a in apolices
        if a.fim_vigencia and hoje <= a.fim_vigencia <= hoje + timedelta(days=JANELA_30) and renovacao_em_aberto(a)
    ]
    return ClientesKpis(
        clientes=db.scalar(select(func.count(Cliente.id)).where(Cliente.ativo.is_(True))) or 0,
        apolices=len(apolices),
        endossos=db.scalar(select(func.count(Endosso.id))) or 0,
        vencimentos_proximos=len(proximos),
    )


def _normalizar_cliente(dados: ClienteIn) -> dict:
    d = dados.model_dump()
    d["nome"] = d["nome"].strip().upper()
    d["cpf_cnpj"] = formatar_documento(d.get("cpf_cnpj"))
    if d.get("uf"):
        d["uf"] = d["uf"].strip().upper()[:2]
    if d.get("setores"):
        d["setores"] = ",".join(s.strip().lower() for s in d["setores"].split(",") if s.strip())
    return d


def _cliente_ou_404(db: Session, cliente_id: int) -> Cliente:
    c = db.get(Cliente, cliente_id)
    if not c:
        raise HTTPException(404, "Cliente não encontrado.")
    return c


def _checar_documento(db: Session, cpf_cnpj: str | None, ignorar_id: int | None = None):
    if not cpf_cnpj:
        return
    existente = db.scalar(select(Cliente).where(Cliente.cpf_cnpj == cpf_cnpj))
    if existente and existente.id != ignorar_id:
        raise HTTPException(409, f"CPF/CNPJ já cadastrado para {existente.nome}.")


@router.post("/clientes", response_model=ClienteOut, status_code=201)
def criar_cliente(dados: ClienteIn, db: Session = Depends(get_db)):
    d = _normalizar_cliente(dados)
    _checar_documento(db, d["cpf_cnpj"])
    c = Cliente(**d)
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


@router.get("/clientes/{cliente_id}", response_model=ClienteOut)
def obter_cliente(cliente_id: int, db: Session = Depends(get_db)):
    return _cliente_ou_404(db, cliente_id)


@router.put("/clientes/{cliente_id}", response_model=ClienteOut)
def atualizar_cliente(cliente_id: int, dados: ClienteIn, db: Session = Depends(get_db)):
    c = _cliente_ou_404(db, cliente_id)
    d = _normalizar_cliente(dados)
    _checar_documento(db, d["cpf_cnpj"], ignorar_id=c.id)
    for k, v in d.items():
        setattr(c, k, v)
    db.commit()
    db.refresh(c)
    return c


# ---------------- Contatos ----------------
@router.get("/clientes/{cliente_id}/contatos", response_model=list[ContatoOut])
def listar_contatos(cliente_id: int, db: Session = Depends(get_db)):
    c = _cliente_ou_404(db, cliente_id)
    return _ordenar_contatos(c.contatos)


def _aplicar_contato(contato: Contato, dados: ContatoIn, db: Session) -> None:
    contato.nome = dados.nome.strip()
    contato.cargo = dados.cargo
    contato.tipo = dados.tipo or "Geral"
    contato.email = dados.email
    contato.principal = dados.principal
    contato.observacoes = dados.observacoes
    contato.telefones.clear()
    db.flush()
    tem_principal = any(t.principal for t in dados.telefones)
    for i, t in enumerate(x for x in dados.telefones if x.numero.strip()):
        contato.telefones.append(
            Telefone(numero=t.numero.strip(), tipo=t.tipo, principal=t.principal or (not tem_principal and i == 0))
        )
    if dados.principal:  # só um contato principal por cliente
        for outro in contato.cliente.contatos:
            if outro is not contato:
                outro.principal = False


@router.post("/clientes/{cliente_id}/contatos", response_model=ContatoOut, status_code=201)
def criar_contato(cliente_id: int, dados: ContatoIn, db: Session = Depends(get_db)):
    cliente = _cliente_ou_404(db, cliente_id)
    contato = Contato(cliente=cliente, nome=dados.nome)
    db.add(contato)
    _aplicar_contato(contato, dados, db)
    db.commit()
    db.refresh(contato)
    return contato


@router.put("/contatos/{contato_id}", response_model=ContatoOut)
def atualizar_contato(contato_id: int, dados: ContatoIn, db: Session = Depends(get_db)):
    contato = db.get(Contato, contato_id)
    if not contato:
        raise HTTPException(404, "Contato não encontrado.")
    _aplicar_contato(contato, dados, db)
    db.commit()
    db.refresh(contato)
    return contato


@router.delete("/contatos/{contato_id}", status_code=204)
def excluir_contato(contato_id: int, db: Session = Depends(get_db)):
    contato = db.get(Contato, contato_id)
    if not contato:
        raise HTTPException(404, "Contato não encontrado.")
    db.delete(contato)
    db.commit()
