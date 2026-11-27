from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base

Money = Numeric(14, 2)


class Seguradora(Base):
    __tablename__ = "seguradoras"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))


class Corretora(Base):
    __tablename__ = "corretoras"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))


class Cliente(Base):
    __tablename__ = "clientes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(200), index=True)
    fantasia: Mapped[str | None] = mapped_column(String(200))
    cpf_cnpj: Mapped[str | None] = mapped_column(String(20), unique=True, index=True)
    ie: Mapped[str | None] = mapped_column(String(30))
    cnae: Mapped[str | None] = mapped_column(String(20))
    descricao_cnae: Mapped[str | None] = mapped_column(String(300))
    logradouro: Mapped[str | None] = mapped_column(String(200))
    numero: Mapped[str | None] = mapped_column(String(20))
    complemento: Mapped[str | None] = mapped_column(String(100))
    bairro: Mapped[str | None] = mapped_column(String(100))
    cidade: Mapped[str | None] = mapped_column(String(100))
    uf: Mapped[str | None] = mapped_column(String(2))
    cep: Mapped[str | None] = mapped_column(String(10))
    email: Mapped[str | None] = mapped_column(String(160))
    setores: Mapped[str | None] = mapped_column(String(200))  # ex.: "frota,vida"
    observacoes: Mapped[str | None] = mapped_column(Text)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime, server_default=text("CURRENT_TIMESTAMP"), onupdate=func.now()
    )

    contatos: Mapped[list[Contato]] = relationship(
        back_populates="cliente", cascade="all, delete-orphan"
    )
    apolices: Mapped[list[Apolice]] = relationship(
        back_populates="cliente", cascade="all, delete-orphan"
    )


class Contato(Base):
    __tablename__ = "contatos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id", ondelete="CASCADE"), index=True)
    nome: Mapped[str] = mapped_column(String(160))
    cargo: Mapped[str | None] = mapped_column(String(100))
    tipo: Mapped[str] = mapped_column(String(40), default="Geral")  # Faturamento, Sinistro, Comercial, Geral
    email: Mapped[str | None] = mapped_column(String(160))
    principal: Mapped[bool] = mapped_column(Boolean, default=False)
    observacoes: Mapped[str | None] = mapped_column(Text)

    cliente: Mapped[Cliente] = relationship(back_populates="contatos")
    telefones: Mapped[list[Telefone]] = relationship(
        back_populates="contato", cascade="all, delete-orphan"
    )


class Telefone(Base):
    __tablename__ = "telefones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    contato_id: Mapped[int] = mapped_column(ForeignKey("contatos.id", ondelete="CASCADE"), index=True)
    numero: Mapped[str] = mapped_column(String(30))
    tipo: Mapped[str] = mapped_column(String(20), default="Celular")  # Celular, Fixo, WhatsApp
    principal: Mapped[bool] = mapped_column(Boolean, default=False)

    contato: Mapped[Contato] = relationship(back_populates="telefones")


class Apolice(Base):
    __tablename__ = "apolices"
    __table_args__ = (UniqueConstraint("seguradora_id", "numero", name="uq_apolice_seguradora_numero"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id", ondelete="CASCADE"), index=True)
    seguradora_id: Mapped[int] = mapped_column(ForeignKey("seguradoras.id"), index=True)
    ramo: Mapped[str] = mapped_column(String(60), default="Frota", index=True)
    numero: Mapped[str] = mapped_column(String(60))
    inicio_vigencia: Mapped[date | None] = mapped_column(Date)
    fim_vigencia: Mapped[date | None] = mapped_column(Date, index=True)
    qtde_itens: Mapped[int] = mapped_column(Integer, default=0)
    premio_total: Mapped[Decimal] = mapped_column(Money, default=0)
    premio_liquido: Mapped[Decimal] = mapped_column(Money, default=0)
    observacoes: Mapped[str | None] = mapped_column(Text)
    cancelada: Mapped[bool] = mapped_column(Boolean, default=False)
    # Acompanhamento de renovação (vindo da planilha da corretora)
    data_60: Mapped[date | None] = mapped_column(Date)
    status_60: Mapped[str | None] = mapped_column(String(60))
    data_30: Mapped[date | None] = mapped_column(Date)
    status_30: Mapped[str | None] = mapped_column(String(60))
    status_renovacao: Mapped[str | None] = mapped_column(String(60))
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime, server_default=text("CURRENT_TIMESTAMP"), onupdate=func.now()
    )

    cliente: Mapped[Cliente] = relationship(back_populates="apolices")
    seguradora: Mapped[Seguradora] = relationship()
    corretoras: Mapped[list[ApoliceCorretora]] = relationship(
        back_populates="apolice", cascade="all, delete-orphan"
    )
    endossos: Mapped[list[Endosso]] = relationship(
        back_populates="apolice", cascade="all, delete-orphan", order_by="Endosso.data.desc()"
    )
    parcelas: Mapped[list[Parcela]] = relationship(
        back_populates="apolice", cascade="all, delete-orphan", order_by="Parcela.numero"
    )
    cotacoes: Mapped[list[Cotacao]] = relationship(
        back_populates="apolice", cascade="all, delete-orphan"
    )
    movimentacoes: Mapped[list[Movimentacao]] = relationship(
        back_populates="apolice", cascade="all, delete-orphan"
    )


class ApoliceCorretora(Base):
    __tablename__ = "apolice_corretoras"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    apolice_id: Mapped[int] = mapped_column(ForeignKey("apolices.id", ondelete="CASCADE"), index=True)
    corretora_id: Mapped[int] = mapped_column(ForeignKey("corretoras.id"), index=True)
    comissao_percentual: Mapped[Decimal] = mapped_column(Numeric(6, 2), default=0)
    comissao_valor: Mapped[Decimal] = mapped_column(Money, default=0)
    principal: Mapped[bool] = mapped_column(Boolean, default=False)

    apolice: Mapped[Apolice] = relationship(back_populates="corretoras")
    corretora: Mapped[Corretora] = relationship()


class Endosso(Base):
    __tablename__ = "endossos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    apolice_id: Mapped[int] = mapped_column(ForeignKey("apolices.id", ondelete="CASCADE"), index=True)
    numero: Mapped[str | None] = mapped_column(String(60))
    data: Mapped[date] = mapped_column(Date)
    itens_incluidos: Mapped[int] = mapped_column(Integer, default=0)
    itens_excluidos: Mapped[int] = mapped_column(Integer, default=0)
    premio: Mapped[Decimal] = mapped_column(Money, default=0)
    descricao: Mapped[str | None] = mapped_column(Text)

    apolice: Mapped[Apolice] = relationship(back_populates="endossos")


class Parcela(Base):
    __tablename__ = "parcelas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    apolice_id: Mapped[int] = mapped_column(ForeignKey("apolices.id", ondelete="CASCADE"), index=True)
    numero: Mapped[int] = mapped_column(Integer)
    vencimento: Mapped[date] = mapped_column(Date, index=True)
    valor: Mapped[Decimal] = mapped_column(Money, default=0)
    data_pagamento: Mapped[date | None] = mapped_column(Date)

    apolice: Mapped[Apolice] = relationship(back_populates="parcelas")


class Cotacao(Base):
    """Cotação de renovação enviada a uma seguradora (alimenta ranking e recusas)."""

    __tablename__ = "cotacoes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    apolice_id: Mapped[int] = mapped_column(ForeignKey("apolices.id", ondelete="CASCADE"), index=True)
    seguradora_id: Mapped[int] = mapped_column(ForeignKey("seguradoras.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="pendente")  # pendente, respondida, recusada
    valor: Mapped[Decimal | None] = mapped_column(Money)
    motivo_recusa: Mapped[str | None] = mapped_column(String(255))
    data: Mapped[date] = mapped_column(Date, default=date.today)

    apolice: Mapped[Apolice] = relationship(back_populates="cotacoes")
    seguradora: Mapped[Seguradora] = relationship()


class Movimentacao(Base):
    """Registro de trabalho feito numa renovação (alimenta execução do dia)."""

    __tablename__ = "movimentacoes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    apolice_id: Mapped[int] = mapped_column(ForeignKey("apolices.id", ondelete="CASCADE"), index=True)
    data_hora: Mapped[datetime] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"), index=True)
    tipo: Mapped[str] = mapped_column(String(40), default="Contato")
    descricao: Mapped[str | None] = mapped_column(Text)
    usuario: Mapped[str | None] = mapped_column(String(100))

    apolice: Mapped[Apolice] = relationship(back_populates="movimentacoes")
