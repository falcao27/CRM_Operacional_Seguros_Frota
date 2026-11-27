from dataclasses import asdict

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from ..database import get_db
from ..services.importador import gerar_modelo, importar_planilha

router = APIRouter(prefix="/api/importacao", tags=["importacao"])

TAMANHO_MAXIMO = 15 * 1024 * 1024  # 15 MB


@router.post("/clientes")
async def importar_clientes(
    arquivo: UploadFile = File(...),
    ramo: str = Form("Frota"),
    db: Session = Depends(get_db),
):
    conteudo = await arquivo.read()
    if not conteudo:
        raise HTTPException(422, "Arquivo vazio.")
    if len(conteudo) > TAMANHO_MAXIMO:
        raise HTTPException(413, "Arquivo maior que 15 MB.")
    try:
        resultado = importar_planilha(db, conteudo, arquivo.filename or "", ramo=ramo)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return asdict(resultado)


@router.get("/modelo")
def baixar_modelo():
    return Response(
        content=gerar_modelo(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="modelo_clientes_frota.xlsx"'},
    )
