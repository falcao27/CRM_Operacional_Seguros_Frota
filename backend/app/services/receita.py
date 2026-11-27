"""Consulta de CNPJ (dados do Comprovante de Inscrição e de Situação Cadastral).

O site oficial da Receita exige captcha, então usamos APIs públicas que espelham a base
oficial de CNPJ da Receita Federal, em ordem de preferência:

1. CNPJ.ws   (publica.cnpj.ws)   – traz também a Inscrição Estadual. Limite: 3 consultas/min.
2. BrasilAPI (brasilapi.com.br)  – sem limite rígido, sem Inscrição Estadual.
3. ReceitaWS (receitaws.com.br)  – limite 3 consultas/min, sem Inscrição Estadual.

Se a primeira fonte responder mas faltar algum campo, as demais completam.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Callable

TIMEOUT = 12
HEADERS = {"User-Agent": "Mozilla/5.0 (PrimeValleFrota)", "Accept": "application/json"}

CAMPOS = [
    "nome", "fantasia", "cpf_cnpj", "ie", "cnae", "descricao_cnae", "logradouro", "numero",
    "complemento", "bairro", "cidade", "uf", "cep", "email",
]


class CnpjErro(Exception):
    def __init__(self, mensagem: str, status: int = 502):
        super().__init__(mensagem)
        self.status = status


def somente_digitos(v: str) -> str:
    return re.sub(r"\D", "", v or "")


def cnpj_valido(cnpj: str) -> bool:
    if len(cnpj) != 14 or cnpj == cnpj[0] * 14:
        return False

    def dv(base: str) -> str:
        pesos = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2][-len(base):]
        resto = sum(int(d) * p for d, p in zip(base, pesos)) % 11
        return "0" if resto < 2 else str(11 - resto)

    return cnpj[12] == dv(cnpj[:12]) and cnpj[13] == dv(cnpj[:13])


def formatar_cnpj(c: str) -> str:
    return f"{c[:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:]}"


def formatar_cep(c: str | None) -> str | None:
    d = somente_digitos(c or "")
    return f"{d[:5]}-{d[5:]}" if len(d) == 8 else (c or None)


def _limpo(v) -> str | None:
    if v is None:
        return None
    s = " ".join(str(v).split()).strip()
    return s or None


def _upper(v) -> str | None:
    s = _limpo(v)
    return s.upper() if s else None


def _get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise CnpjErro("CNPJ não encontrado na base da Receita Federal.", 404) from e
        if e.code == 429:
            raise CnpjErro("Limite de consultas atingido. Aguarde 1 minuto.", 429) from e
        raise CnpjErro(f"Serviço de consulta respondeu HTTP {e.code}.") from e
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
        raise CnpjErro(f"Serviço de consulta indisponível ({e}).") from e


def _qsa(socios: list[tuple[str | None, str | None]]) -> str | None:
    itens = [f"{n} - {q}" if q else n for n, q in socios if n]
    return "QSA: " + " | ".join(itens) if itens else None


# ---------------- fontes ----------------
def _cnpj_ws(cnpj: str) -> dict:
    d = _get_json(f"https://publica.cnpj.ws/cnpj/{cnpj}")
    e = d.get("estabelecimento") or {}
    uf = (e.get("estado") or {}).get("sigla")
    ie = None
    inscricoes = e.get("inscricoes_estaduais") or []
    candidatas = sorted(
        inscricoes,
        key=lambda i: (not i.get("ativo"), ((i.get("estado") or {}).get("sigla") != uf)),
    )
    if candidatas:
        ie = candidatas[0].get("inscricao_estadual")
    ativ = e.get("atividade_principal") or {}
    tel = f"({e.get('ddd1')}) {e.get('telefone1')}" if e.get("telefone1") else None
    return {
        "dados": {
            "nome": _upper(d.get("razao_social")),
            "fantasia": _upper(e.get("nome_fantasia")),
            "ie": _limpo(ie),
            "cnae": somente_digitos(ativ.get("id") or ativ.get("subclasse") or "") or None,
            "descricao_cnae": _limpo(ativ.get("descricao")),
            "logradouro": _upper(" ".join(filter(None, [e.get("tipo_logradouro"), e.get("logradouro")]))),
            "numero": _upper(e.get("numero")),
            "complemento": _upper(e.get("complemento")),
            "bairro": _upper(e.get("bairro")),
            "cidade": _upper((e.get("cidade") or {}).get("nome")),
            "uf": _upper(uf),
            "cep": formatar_cep(e.get("cep")),
            "email": _limpo((e.get("email") or "").lower()),
        },
        "situacao": _upper(e.get("situacao_cadastral")),
        "data_abertura": e.get("data_inicio_atividade"),
        "telefone": tel,
        "qsa": _qsa([(s.get("nome"), (s.get("qualificacao_socio") or {}).get("descricao")) for s in d.get("socios") or []]),
    }


def _brasil_api(cnpj: str) -> dict:
    d = _get_json(f"https://brasilapi.com.br/api/cnpj/v1/{cnpj}")
    tel = _limpo(d.get("ddd_telefone_1"))
    if tel and len(somente_digitos(tel)) >= 10:
        t = somente_digitos(tel)
        tel = f"({t[:2]}) {t[2:]}"
    return {
        "dados": {
            "nome": _upper(d.get("razao_social")),
            "fantasia": _upper(d.get("nome_fantasia")),
            "ie": None,
            "cnae": str(d["cnae_fiscal"]) if d.get("cnae_fiscal") else None,
            "descricao_cnae": _limpo(d.get("cnae_fiscal_descricao")),
            "logradouro": _upper(" ".join(filter(None, [d.get("descricao_tipo_de_logradouro"), d.get("logradouro")]))),
            "numero": _upper(d.get("numero")),
            "complemento": _upper(d.get("complemento")),
            "bairro": _upper(d.get("bairro")),
            "cidade": _upper(d.get("municipio")),
            "uf": _upper(d.get("uf")),
            "cep": formatar_cep(d.get("cep")),
            "email": _limpo((d.get("email") or "").lower()),
        },
        "situacao": _upper(d.get("descricao_situacao_cadastral")),
        "data_abertura": d.get("data_inicio_atividade"),
        "telefone": tel,
        "qsa": _qsa([(s.get("nome_socio"), s.get("qualificacao_socio")) for s in d.get("qsa") or []]),
    }


def _receita_ws(cnpj: str) -> dict:
    d = _get_json(f"https://receitaws.com.br/v1/cnpj/{cnpj}")
    if d.get("status") == "ERROR":
        msg = d.get("message") or "CNPJ não encontrado."
        raise CnpjErro(msg, 404 if "inv" in msg.lower() or "encontr" in msg.lower() else 502)
    ativ = (d.get("atividade_principal") or [{}])[0]
    return {
        "dados": {
            "nome": _upper(d.get("nome")),
            "fantasia": _upper(d.get("fantasia")),
            "ie": None,
            "cnae": somente_digitos(ativ.get("code") or "") or None,
            "descricao_cnae": _limpo(ativ.get("text")),
            "logradouro": _upper(d.get("logradouro")),
            "numero": _upper(d.get("numero")),
            "complemento": _upper(d.get("complemento")),
            "bairro": _upper(d.get("bairro")),
            "cidade": _upper(d.get("municipio")),
            "uf": _upper(d.get("uf")),
            "cep": formatar_cep(d.get("cep")),
            "email": _limpo((d.get("email") or "").lower()),
        },
        "situacao": _upper(d.get("situacao")),
        "data_abertura": d.get("abertura"),
        "telefone": _limpo(d.get("telefone")),
        "qsa": _qsa([(s.get("nome"), s.get("qual")) for s in d.get("qsa") or []]),
    }


FONTES: list[tuple[str, Callable[[str], dict]]] = [
    ("CNPJ.ws", _cnpj_ws),
    ("BrasilAPI", _brasil_api),
    ("ReceitaWS", _receita_ws),
]


def consultar_cnpj(valor: str) -> dict:
    cnpj = somente_digitos(valor)
    if len(cnpj) != 14:
        raise CnpjErro("A consulta automática funciona apenas para CNPJ (14 dígitos).", 422)
    if not cnpj_valido(cnpj):
        raise CnpjErro("CNPJ inválido (dígitos verificadores não conferem).", 422)

    resultado: dict | None = None
    fontes_usadas: list[str] = []
    erros: list[CnpjErro] = []
    for nome, fonte in FONTES:
        try:
            r = fonte(cnpj)
        except CnpjErro as e:
            erros.append(e)
            continue
        fontes_usadas.append(nome)
        if resultado is None:
            resultado = r
        else:  # completa campos vazios com a fonte seguinte
            for k, v in r["dados"].items():
                if not resultado["dados"].get(k) and v:
                    resultado["dados"][k] = v
            for k in ("situacao", "data_abertura", "telefone", "qsa"):
                resultado[k] = resultado.get(k) or r.get(k)
        faltando = [k for k in ("nome", "cnae", "logradouro", "cidade", "uf", "cep") if not resultado["dados"].get(k)]
        if not faltando:
            break

    if resultado is None:
        nao_encontrado = [e for e in erros if e.status == 404]
        if nao_encontrado and len(nao_encontrado) == len(erros):
            raise nao_encontrado[0]
        limite = [e for e in erros if e.status == 429]
        raise limite[0] if len(limite) == len(erros) else (erros[0] if erros else CnpjErro("Falha na consulta."))

    resultado["dados"]["cpf_cnpj"] = formatar_cnpj(cnpj)
    resultado["dados"] = {k: resultado["dados"].get(k) for k in CAMPOS}
    resultado["fontes"] = fontes_usadas
    return resultado
