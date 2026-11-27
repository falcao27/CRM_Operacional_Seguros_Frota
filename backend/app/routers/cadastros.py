from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Apolice, Corretora, Seguradora
from ..schemas import CorretoraIn, CorretoraOut, SeguradoraIn, SeguradoraOut

router = APIRouter(prefix="/api", tags=["cadastros"])

RAMOS_PADRAO = ["Frota", "Auto", "Vida", "Transportes", "RC", "Patrimonial", "Saúde"]


@router.get("/seguradoras", response_model=list[SeguradoraOut])
def listar_seguradoras(db: Session = Depends(get_db)):
    return db.scalars(select(Seguradora).order_by(Seguradora.nome)).all()


@router.post("/seguradoras", response_model=SeguradoraOut, status_code=201)
def criar_seguradora(dados: SeguradoraIn, db: Session = Depends(get_db)):
    nome = dados.nome.strip().upper()
    if db.scalar(select(Seguradora).where(Seguradora.nome == nome)):
        raise HTTPException(409, "Seguradora já cadastrada.")
    s = Seguradora(nome=nome, ativo=dados.ativo)
    db.add(s)
    db.commit()
    return s


@router.get("/corretoras", response_model=list[CorretoraOut])
def listar_corretoras(db: Session = Depends(get_db)):
    return db.scalars(select(Corretora).order_by(Corretora.nome)).all()


@router.post("/corretoras", response_model=CorretoraOut, status_code=201)
def criar_corretora(dados: CorretoraIn, db: Session = Depends(get_db)):
    nome = dados.nome.strip().upper()
    if db.scalar(select(Corretora).where(Corretora.nome == nome)):
        raise HTTPException(409, "Corretora já cadastrada.")
    c = Corretora(nome=nome, ativo=dados.ativo)
    db.add(c)
    db.commit()
    return c


@router.get("/ramos", response_model=list[str])
def listar_ramos(db: Session = Depends(get_db)):
    usados = {r for r in db.scalars(select(Apolice.ramo).distinct()) if r}
    return sorted(set(RAMOS_PADRAO) | usados)
