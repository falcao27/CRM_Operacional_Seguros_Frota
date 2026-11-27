from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- Cadastros auxiliares ----------
class SeguradoraOut(ORM):
    id: int
    nome: str
    ativo: bool


class SeguradoraIn(BaseModel):
    nome: str
    ativo: bool = True


class CorretoraOut(ORM):
    id: int
    nome: str
    ativo: bool


class CorretoraIn(BaseModel):
    nome: str
    ativo: bool = True


# ---------- Cliente ----------
class ClienteBase(BaseModel):
    nome: str
    fantasia: str | None = None
    cpf_cnpj: str | None = None
    ie: str | None = None
    cnae: str | None = None
    descricao_cnae: str | None = None
    logradouro: str | None = None
    numero: str | None = None
    complemento: str | None = None
    bairro: str | None = None
    cidade: str | None = None
    uf: str | None = None
    cep: str | None = None
    email: str | None = None
    setores: str | None = None
    observacoes: str | None = None
    ativo: bool = True


class ClienteIn(ClienteBase):
    pass


class ClienteOut(ClienteBase, ORM):
    id: int
    criado_em: datetime | None = None
    atualizado_em: datetime | None = None


class ContatoResumo(BaseModel):
    nome: str | None = None
    telefone: str | None = None


class ClienteListItem(BaseModel):
    id: int
    nome: str
    fantasia: str | None
    cpf_cnpj: str | None
    ramos: list[str]
    contato_faturamento: ContatoResumo
    total_apolices: int
    proximo_vencimento: date | None
    ativo: bool


class ClientesKpis(BaseModel):
    clientes: int
    apolices: int
    endossos: int
    vencimentos_proximos: int


class ClienteListResponse(BaseModel):
    items: list[ClienteListItem]
    total: int
    kpis: ClientesKpis


# ---------- Contatos ----------
class TelefoneIn(BaseModel):
    numero: str
    tipo: str = "Celular"
    principal: bool = False


class TelefoneOut(TelefoneIn, ORM):
    id: int


class ContatoIn(BaseModel):
    nome: str
    cargo: str | None = None
    tipo: str = "Geral"
    email: str | None = None
    principal: bool = False
    observacoes: str | None = None
    telefones: list[TelefoneIn] = Field(default_factory=list)


class ContatoOut(ORM):
    id: int
    cliente_id: int
    nome: str
    cargo: str | None
    tipo: str
    email: str | None
    principal: bool
    observacoes: str | None
    telefones: list[TelefoneOut]


# ---------- Apólices ----------
class ApoliceCorretoraIn(BaseModel):
    corretora_id: int
    comissao_percentual: Decimal = Decimal("0")
    comissao_valor: Decimal = Decimal("0")
    principal: bool = False


class ApoliceCorretoraOut(ApoliceCorretoraIn, ORM):
    id: int
    corretora_nome: str | None = None


class ApoliceIn(BaseModel):
    seguradora_id: int
    ramo: str = "Frota"
    numero: str
    inicio_vigencia: date
    fim_vigencia: date
    qtde_itens: int = 0
    premio_total: Decimal = Decimal("0")
    premio_liquido: Decimal = Decimal("0")
    observacoes: str | None = None
    cancelada: bool = False
    status_renovacao: str | None = None
    corretoras: list[ApoliceCorretoraIn] = Field(default_factory=list)


class ApoliceOut(BaseModel):
    id: int
    cliente_id: int
    seguradora_id: int
    seguradora_nome: str
    ramo: str
    numero: str
    inicio_vigencia: date | None
    fim_vigencia: date | None
    qtde_itens: int
    itens_atuais: int
    premio_total: Decimal
    premio_liquido: Decimal
    observacoes: str | None
    cancelada: bool
    status: str
    data_60: date | None
    status_60: str | None
    data_30: date | None
    status_30: str | None
    status_renovacao: str | None
    total_endossos: int
    corretoras: list[ApoliceCorretoraOut]


# ---------- Endossos ----------
class EndossoIn(BaseModel):
    numero: str | None = None
    data: date
    itens_incluidos: int = 0
    itens_excluidos: int = 0
    premio: Decimal = Decimal("0")
    descricao: str | None = None


class EndossoOut(EndossoIn, ORM):
    id: int
    apolice_id: int


# ---------- Movimentações ----------
class MovimentacaoIn(BaseModel):
    tipo: str = "Contato"
    descricao: str | None = None
    usuario: str | None = None


class MovimentacaoOut(MovimentacaoIn, ORM):
    id: int
    apolice_id: int
    data_hora: datetime
