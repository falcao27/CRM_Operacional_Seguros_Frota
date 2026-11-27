"""Cria as tabelas e (opcionalmente) carrega dados de demonstração.

Uso:
    python seed.py           # só cria tabelas + seguradoras/corretora base
    python seed.py --demo    # também cria clientes, apólices, endossos, parcelas e cotações fictícios
"""

import random
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.models import (
    Apolice, ApoliceCorretora, Cliente, Contato, Corretora, Cotacao, Endosso, Movimentacao, Parcela,
    Seguradora, Telefone,
)

SEGURADORAS = [
    "ALLIANZ", "BRADESCO", "HDI", "SURA", "TOKIO MARINE", "ZURICH", "PORTO SEGURO", "MAPFRE",
    "LIBERTY", "SOMPO", "AZUL", "SANCOR", "MITSUI", "AXA", "ITAÚ", "YELUM", "SUHAI", "EZZE",
]
CORRETORAS = ["PRIME VALLE", "PRIME VALLE FILIAL"]

CLIENTES_DEMO = [
    ("SILVEIRA LOCACAO DE EQUIPAMENTOS EIRELI", "SILVEIRA LOCACAO"),
    ("CASA GONCALVES COMERCIAL DE FERRAGENS LTDA", "CASA GONCALVES"),
    ("BL SOLUCOES LTDA", "BL SOLUÇÕES"),
    ("GGFT TRANSPORTES E ARMAZENS LTDA", "GGFT"),
    ("GIDALTO TRANSPORTES E ESCAVACOES LTDA", "GIDALTO"),
    ("TRANSPORTADORA ROLIM LTDA", "ROLIM"),
    ("EZ TRANSPORTE E LOGISTICA LTDA", "EZ LOG"),
    ("A & T TRANSPORTES LTDA.", "AT TRANSPORTES"),
    ("A D S COMERCIO TRANSPORTES E SERVICOS LTDA", "A D S TRANSPORTES"),
    ("A L TRANSPORTES LTDA", "A L TRANSPORTES"),
    ("ACOMETAL COMERCIO DE ACOS LTDA", "ACOMETAL"),
    ("VALE DO JAGUARIBE LOGISTICA LTDA", "VJ LOG"),
    ("NORDESTE CARGAS RAPIDAS LTDA", "NORDESTE CARGAS"),
    ("CEARA MAQUINAS PESADAS LTDA", "CE MAQUINAS"),
    ("SERTAO DISTRIBUIDORA DE ALIMENTOS LTDA", "SERTAO ALIMENTOS"),
    ("FORTAL FRIOS TRANSPORTES LTDA", "FORTAL FRIOS"),
]
MOTIVOS = ["Sinistralidade elevada", "Região de risco", "Perfil de carga", "Idade da frota", "Fora da política de aceitação"]


def cnpj_fake(i: int) -> str:
    base = f"{10 + i:02d}{random.randint(100, 999)}{random.randint(100, 999)}0001{random.randint(10, 99)}"
    return f"{base[:2]}.{base[2:5]}.{base[5:8]}/{base[8:12]}-{base[12:]}"


def base(db):
    for nome in SEGURADORAS:
        if not db.scalar(select(Seguradora).where(Seguradora.nome == nome)):
            db.add(Seguradora(nome=nome))
    for nome in CORRETORAS:
        if not db.scalar(select(Corretora).where(Corretora.nome == nome)):
            db.add(Corretora(nome=nome))
    db.commit()


def demo(db):
    random.seed(42)
    hoje = date.today()
    segs = db.scalars(select(Seguradora)).all()
    seg = {s.nome: s for s in segs}
    corretora = db.scalar(select(Corretora).where(Corretora.nome == "PRIME VALLE"))
    dias_venc = [0, 3, 5, 7, 8, 14, 16, 20, 24, 28, 35, 41, 47, 52, 58, 120]
    nomes_seg = ["BRADESCO", "BRADESCO", "SURA", "SURA", "ALLIANZ", "TOKIO MARINE", "HDI", "BRADESCO",
                 "ZURICH", "PORTO SEGURO", "MAPFRE", "ALLIANZ", "HDI", "LIBERTY", "SOMPO", "TOKIO MARINE"]

    for i, (nome, fantasia) in enumerate(CLIENTES_DEMO):
        if db.scalar(select(Cliente).where(Cliente.nome == nome)):
            continue
        cli = Cliente(
            nome=nome, fantasia=fantasia, cpf_cnpj=cnpj_fake(i), ie=str(random.randint(10**8, 10**9 - 1)),
            cnae="4930202",
            descricao_cnae="Transporte rodoviário de carga, exceto produtos perigosos e mudanças, intermunicipal, interestadual e internacional",
            logradouro="RUA PRINCIPAL", numero=str(random.randint(10, 999)), bairro="CENTRO",
            cidade=random.choice(["FORTALEZA", "QUIXERE", "LIMOEIRO DO NORTE", "RUSSAS", "MOSSORO"]),
            uf="CE", cep="62920-000", setores="frota" + (",vida" if i % 3 == 0 else ""), ativo=True,
        )
        cli.contatos.append(Contato(nome="Faturamento", tipo="Faturamento", principal=True,
                                    telefones=[Telefone(numero=f"(85) 9{random.randint(8000, 9999)}-{random.randint(1000, 9999)}", principal=True)]))
        db.add(cli)
        db.flush()

        fim = hoje + timedelta(days=dias_venc[i])
        premio = Decimal(random.randint(8, 90) * 1000)
        ap = Apolice(
            cliente_id=cli.id, seguradora_id=seg[nomes_seg[i]].id, ramo="Frota",
            numero=str(random.randint(10**5, 10**9)), inicio_vigencia=fim - timedelta(days=365), fim_vigencia=fim,
            qtde_itens=random.randint(3, 25), premio_total=premio, premio_liquido=(premio * Decimal("0.8")).quantize(Decimal("1")),
            data_60=fim - timedelta(days=60), status_60="OK", data_30=fim - timedelta(days=30),
            status_30="PENDENTE" if dias_venc[i] <= 30 else None, status_renovacao="EM COTAÇÃO",
        )
        ap.corretoras.append(ApoliceCorretora(corretora_id=corretora.id, comissao_percentual=Decimal(10),
                                              comissao_valor=ap.premio_liquido / 10, principal=True))
        db.add(ap)
        db.flush()

        if i % 4 == 0:
            ap.endossos.append(Endosso(numero=None, data=hoje - timedelta(days=40), itens_incluidos=2, itens_excluidos=1, premio=Decimal(350)))
        # parcelas: 10x mensais a partir do início da vigência
        for n in range(1, 11):
            venc = ap.inicio_vigencia + timedelta(days=30 * n)
            pago = venc < hoje and random.random() > 0.08
            ap.parcelas.append(Parcela(numero=n, vencimento=venc, valor=(ap.premio_total / 10).quantize(Decimal("0.01")),
                                       data_pagamento=venc if pago else None))
        # cotações de renovação
        if dias_venc[i] <= 60:
            for s in random.sample(segs[:10], 3):
                st = random.choice(["respondida", "respondida", "recusada", "pendente"])
                db.add(Cotacao(apolice_id=ap.id, seguradora_id=s.id, status=st, data=hoje - timedelta(days=random.randint(1, 20)),
                               valor=premio * Decimal(random.uniform(0.85, 1.25)) if st == "respondida" else None,
                               motivo_recusa=random.choice(MOTIVOS) if st == "recusada" else None))
        if i in (3, 6):
            db.add(Movimentacao(apolice_id=ap.id, tipo="Contato", descricao="Retorno do cliente", usuario="demo",
                                data_hora=datetime.now()))
    db.commit()


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        base(db)
        if "--demo" in sys.argv:
            demo(db)
    print("Banco pronto.")
