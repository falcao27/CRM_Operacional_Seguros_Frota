from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import models  # noqa: F401 - registra as tabelas
from .config import CORS_ORIGINS, FRONTEND_DIST
from .database import Base, engine
from .routers import apolices, cadastros, clientes, cnpj, dashboard, importacao


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)  # cria as tabelas que ainda não existem
    yield


app = FastAPI(title="Prime Valle — Ramos Frota", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=CORS_ORIGINS != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (dashboard, clientes, apolices, cadastros, importacao, cnpj):
    app.include_router(r.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


# Em produção o próprio backend pode servir o build do front (frontend/dist)
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{caminho:path}", include_in_schema=False)
    def spa(caminho: str):
        arquivo = FRONTEND_DIST / caminho
        if caminho and arquivo.is_file():
            return FileResponse(arquivo)
        return FileResponse(FRONTEND_DIST / "index.html")
