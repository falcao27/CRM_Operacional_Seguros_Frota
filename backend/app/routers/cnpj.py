from fastapi import APIRouter, HTTPException

from ..services.receita import CnpjErro, consultar_cnpj

router = APIRouter(prefix="/api/cnpj", tags=["cnpj"])


@router.get("/{cnpj}")
def consultar(cnpj: str):
    """Dados do Comprovante de Inscrição e de Situação Cadastral para preencher o cliente."""
    try:
        return consultar_cnpj(cnpj)
    except CnpjErro as e:
        raise HTTPException(e.status, str(e)) from e
