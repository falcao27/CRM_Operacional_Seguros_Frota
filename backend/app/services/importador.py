"""Importação da planilha de clientes/apólices da corretora.

Colunas esperadas (ordem livre, cabeçalho em qualquer linha das 15 primeiras):
SEGURADORA | CORRETORA | APÓLICE | CPF/CNPJ | NOME DO CLIENTE | INÍCIO VIGÊNCIA |
FIM VIGÊNCIA | 60 DIAS | STATUS | 30 DIAS | STATUS | STATUS RENOV.

As duas colunas "STATUS" são resolvidas pela posição: a que vem depois de "60 DIAS"
é o status da janela de 60 dias e a que vem depois de "30 DIAS" é o da janela de 30.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from openpyxl import Workbook, load_workbook
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Apolice, ApoliceCorretora, Cliente, Corretora, Seguradora
from .renovacao import normalizar

CABECALHOS = [
    "SEGURADORA", "CORRETORA", "APÓLICE", "CPF/CNPJ", "NOME DO CLIENTE", "INÍCIO VIGÊNCIA",
    "FIM VIGÊNCIA", "60 DIAS", "STATUS", "30 DIAS", "STATUS", "STATUS RENOV.",
]


@dataclass
class ResultadoImportacao:
    linhas_lidas: int = 0
    clientes_criados: int = 0
    clientes_atualizados: int = 0
    apolices_criadas: int = 0
    apolices_atualizadas: int = 0
    seguradoras_criadas: int = 0
    corretoras_criadas: int = 0
    ignoradas: int = 0
    erros: list[dict] = field(default_factory=list)


# ---------------- leitura ----------------
def _ler_linhas(conteudo: bytes, nome_arquivo: str) -> list[list]:
    nome = nome_arquivo.lower()
    if nome.endswith((".xlsx", ".xlsm")):
        wb = load_workbook(io.BytesIO(conteudo), data_only=True, read_only=True)
        ws = wb.worksheets[0]
        return [list(r) for r in ws.iter_rows(values_only=True)]
    if nome.endswith(".csv") or nome.endswith(".txt"):
        texto = None
        for enc in ("utf-8-sig", "latin-1"):
            try:
                texto = conteudo.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        amostra = texto[:4096]
        delim = ";" if amostra.count(";") >= amostra.count(",") else ","
        if amostra.count("\t") > max(amostra.count(";"), amostra.count(",")):
            delim = "\t"
        return [row for row in csv.reader(io.StringIO(texto), delimiter=delim)]
    raise ValueError("Formato não suportado. Envie .xlsx ou .csv.")


def _mapear_colunas(cabecalho: list) -> dict[str, int]:
    mapa: dict[str, int] = {}
    ultimo_janela = None
    for idx, valor in enumerate(cabecalho):
        h = normalizar(valor).rstrip(".").strip()
        if not h:
            continue
        if h == "SEGURADORA":
            mapa["seguradora"] = idx
        elif h in ("CORRETORA", "CORRETOR"):
            mapa["corretora"] = idx
        elif h in ("APOLICE", "N APOLICE", "NUMERO APOLICE", "NO APOLICE"):
            mapa["apolice"] = idx
        elif h.replace(" ", "") in ("CPF/CNPJ", "CPFCNPJ", "CNPJ", "CPF", "CNPJ/CPF"):
            mapa["cpf_cnpj"] = idx
        elif h in ("NOME DO CLIENTE", "CLIENTE", "SEGURADO", "NOME"):
            mapa["nome"] = idx
        elif h.startswith("INICIO"):
            mapa["inicio"] = idx
        elif h.startswith("FIM"):
            mapa["fim"] = idx
        elif h in ("60 DIAS", "60D"):
            mapa["data_60"] = idx
            ultimo_janela = "60"
        elif h in ("30 DIAS", "30D"):
            mapa["data_30"] = idx
            ultimo_janela = "30"
        elif h.startswith("STATUS RENOV") or h == "STATUS RENOVACAO":
            mapa["status_renovacao"] = idx
        elif h == "STATUS":
            if ultimo_janela == "60" and "status_60" not in mapa:
                mapa["status_60"] = idx
            elif ultimo_janela == "30" and "status_30" not in mapa:
                mapa["status_30"] = idx
            elif "status_60" not in mapa:
                mapa["status_60"] = idx
            elif "status_30" not in mapa:
                mapa["status_30"] = idx
    return mapa


def _localizar_cabecalho(linhas: list[list]) -> tuple[int, dict[str, int]]:
    for i, linha in enumerate(linhas[:15]):
        mapa = _mapear_colunas(linha)
        if {"seguradora", "apolice", "nome"} <= mapa.keys():
            return i, mapa
    raise ValueError(
        "Cabeçalho não encontrado. A planilha precisa das colunas SEGURADORA, APÓLICE e NOME DO CLIENTE."
    )


# ---------------- conversões ----------------
def _texto(v) -> str | None:
    if v is None:
        return None
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    s = str(v).strip()
    return s or None


def _data(v) -> date | None:
    if v is None or v == "":
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    if isinstance(v, (int, float)):  # serial do Excel
        return date(1899, 12, 30) + timedelta(days=int(v))
    s = str(v).strip()
    for fmt in ("%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d", "%d-%m-%Y", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def formatar_documento(v) -> str | None:
    s = _texto(v)
    if not s:
        return None
    digitos = re.sub(r"\D", "", s)
    if not digitos:
        return None
    if len(digitos) <= 11:
        d = digitos.zfill(11)
        return f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}"
    d = digitos.zfill(14)[-14:]
    return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"


# ---------------- persistência ----------------
def _obter_seguradora(db: Session, nome: str, res: ResultadoImportacao, cache: dict) -> Seguradora:
    chave = normalizar(nome)
    if chave in cache:
        return cache[chave]
    for s in db.scalars(select(Seguradora)):
        cache.setdefault(normalizar(s.nome), s)
    if chave not in cache:
        s = Seguradora(nome=nome.strip().upper())
        db.add(s)
        db.flush()
        cache[chave] = s
        res.seguradoras_criadas += 1
    return cache[chave]


def _obter_corretora(db: Session, nome: str, res: ResultadoImportacao, cache: dict) -> Corretora:
    chave = normalizar(nome)
    if chave in cache:
        return cache[chave]
    for c in db.scalars(select(Corretora)):
        cache.setdefault(normalizar(c.nome), c)
    if chave not in cache:
        c = Corretora(nome=nome.strip().upper())
        db.add(c)
        db.flush()
        cache[chave] = c
        res.corretoras_criadas += 1
    return cache[chave]


def _adicionar_setor(cliente: Cliente, setor: str) -> None:
    setores = [s.strip() for s in (cliente.setores or "").split(",") if s.strip()]
    if setor not in [s.lower() for s in setores]:
        setores.append(setor)
    cliente.setores = ",".join(setores)


def importar_planilha(db: Session, conteudo: bytes, nome_arquivo: str, ramo: str = "Frota") -> ResultadoImportacao:
    linhas = _ler_linhas(conteudo, nome_arquivo)
    idx_cab, mapa = _localizar_cabecalho(linhas)
    res = ResultadoImportacao()
    cache_seg: dict = {}
    cache_cor: dict = {}
    clientes_vistos: set[int] = set()

    def col(linha: list, chave: str):
        i = mapa.get(chave)
        return linha[i] if i is not None and i < len(linha) else None

    for n, linha in enumerate(linhas[idx_cab + 1:], start=idx_cab + 2):
        if not linha or all(_texto(c) is None for c in linha):
            continue
        res.linhas_lidas += 1
        savepoint = db.begin_nested()
        try:
            nome_seg = _texto(col(linha, "seguradora"))
            numero = _texto(col(linha, "apolice"))
            nome_cli = _texto(col(linha, "nome"))
            if not (nome_seg and numero and nome_cli):
                savepoint.rollback()
                res.ignoradas += 1
                res.erros.append({"linha": n, "mensagem": "Seguradora, apólice ou nome do cliente em branco."})
                continue

            documento = formatar_documento(col(linha, "cpf_cnpj"))
            seguradora = _obter_seguradora(db, nome_seg, res, cache_seg)

            # Cliente: casa por CPF/CNPJ; sem documento, casa pelo nome
            cliente = None
            if documento:
                cliente = db.scalar(select(Cliente).where(Cliente.cpf_cnpj == documento))
            if cliente is None:
                cliente = db.scalar(select(Cliente).where(Cliente.nome == nome_cli.upper()))
            if cliente is None:
                cliente = Cliente(nome=nome_cli.upper(), cpf_cnpj=documento, ativo=True)
                db.add(cliente)
                db.flush()
                res.clientes_criados += 1
            elif cliente.id not in clientes_vistos:
                res.clientes_atualizados += 1
                if documento and not cliente.cpf_cnpj:
                    cliente.cpf_cnpj = documento
            clientes_vistos.add(cliente.id)
            _adicionar_setor(cliente, ramo.lower())

            apolice = db.scalar(
                select(Apolice).where(Apolice.seguradora_id == seguradora.id, Apolice.numero == numero)
            )
            if apolice is None:
                apolice = Apolice(cliente_id=cliente.id, seguradora_id=seguradora.id, numero=numero, ramo=ramo)
                db.add(apolice)
                res.apolices_criadas += 1
            else:
                apolice.cliente_id = cliente.id
                res.apolices_atualizadas += 1

            inicio, fim = _data(col(linha, "inicio")), _data(col(linha, "fim"))
            if inicio:
                apolice.inicio_vigencia = inicio
            if fim:
                apolice.fim_vigencia = fim
            apolice.data_60 = _data(col(linha, "data_60")) or (fim - timedelta(days=60) if fim else None)
            apolice.status_60 = _texto(col(linha, "status_60"))
            apolice.data_30 = _data(col(linha, "data_30")) or (fim - timedelta(days=30) if fim else None)
            apolice.status_30 = _texto(col(linha, "status_30"))
            apolice.status_renovacao = _texto(col(linha, "status_renovacao"))
            db.flush()

            nome_cor = _texto(col(linha, "corretora"))
            if nome_cor:
                corretora = _obter_corretora(db, nome_cor, res, cache_cor)
                if not any(ac.corretora_id == corretora.id for ac in apolice.corretoras):
                    apolice.corretoras.append(
                        ApoliceCorretora(corretora_id=corretora.id, principal=not apolice.corretoras)
                    )
            savepoint.commit()
        except Exception as exc:  # noqa: BLE001 - registra e segue para a próxima linha
            savepoint.rollback()
            res.ignoradas += 1
            res.erros.append({"linha": n, "mensagem": str(exc)[:300]})
            cache_seg.clear()
            cache_cor.clear()
            continue

    db.commit()
    return res


def gerar_modelo() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Clientes"
    ws.append(CABECALHOS)
    ws.append([
        "BRADESCO", "PRIME VALLE", "462602", "12.345.678/0001-90", "EMPRESA EXEMPLO LTDA",
        "27/11/2025", "27/11/2026", "28/09/2026", "OK", "28/10/2026", "PENDENTE", "EM COTAÇÃO",
    ])
    for i, largura in enumerate([16, 18, 16, 22, 40, 16, 16, 12, 12, 12, 12, 16], start=1):
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = largura
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
