# Prime Valle Corretora de Seguros · Acompanhamento Ramos Frota

Backend **Python (FastAPI + SQLAlchemy)**, frontend **TypeScript (React + Vite)** e banco **MySQL 8**.

| Menu | Rota | Situação |
|---|---|---|
| Dashboard | `/ramos/frota/dashboard` | ✅ pronto |
| Clientes | `/ramos/frota/clientes` | ✅ pronto |
| Leads | `/ramos/frota/leads` | rota/menu criados (em construção) |
| Agenda | `/ramos/frota/agenda` | rota/menu criados (em construção) |
| Renovações | `/renovacoes` | rota/menu criados (em construção) |
| Acessos | `/acessos` | rota/menu criados (em construção) |

## 1. Banco MySQL

```sql
CREATE DATABASE prime_valle_frota CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

As tabelas são criadas automaticamente quando o backend sobe. Se preferir criar na mão, use `backend/schema.sql`.

## 2. Backend (porta 8000)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # ajuste DATABASE_URL com usuário/senha do MySQL
python seed.py              # cria tabelas + seguradoras/corretora base
# python seed.py --demo     # (opcional) carrega dados fictícios para testar
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Documentação interativa da API: `http://<servidor>:8000/docs`

## 3. Frontend (porta 8082)

```bash
cd frontend
npm install
npm run dev                 # http://192.168.0.87:8082 (proxy /api -> 127.0.0.1:8000)
```

Produção: `npm run build` gera `frontend/dist`. Você pode servir com `npm run preview` (porta 8082)
ou deixar o próprio FastAPI servir o build (ele detecta `frontend/dist` sozinho e atende o SPA na porta do backend).

## Regras de negócio

**Janelas de renovação** (dias até o fim da vigência, somente renovações em aberto — `status_renovacao` diferente de RENOVADA/PERDIDA/CANCELADA):

- **Gerência**: 0 a 5 dias · **Cotação 30 dias**: 6 a 30 · **Cotação 60 dias**: 31 a 60
- *Janela 30 dias* = 0–30; *Janela 60 dias* = 31–60; *Renovações do mês* = fim de vigência no mês corrente.

**Execução do dia**: renovações da carteira (0–60 dias) com ao menos uma movimentação registrada hoje.
Cadastrar/editar apólice, lançar endosso ou cotação registra movimentação automaticamente; o botão
“Trabalhada” em *Pendências do dia* registra manualmente. *Status da manhã*: ≥80% No ritmo; até 12h ou ≥40% Acompanhar; senão Crítico.

**Parcelas**: *Pendentes* = vencidas e não pagas · *Em dia* = pagas · *A vencer* = não pagas com vencimento nos próximos 30 dias.

**Ranking de competitividade**: média do valor das cotações *respondidas* por seguradora (menor primeiro).
**Recusas por seguradora**: cotações com status *recusada*, taxa sobre o total enviado e motivo mais frequente.
**Leitura executiva**: texto gerado a partir desses indicadores.

## Importação da planilha (Clientes › Anexar planilha)

Aceita `.xlsx` ou `.csv` (`;` ou `,`). O cabeçalho pode estar em qualquer uma das 15 primeiras linhas:

`SEGURADORA | CORRETORA | APÓLICE | CPF/CNPJ | NOME DO CLIENTE | INÍCIO VIGÊNCIA | FIM VIGÊNCIA | 60 DIAS | STATUS | 30 DIAS | STATUS | STATUS RENOV.`

- As duas colunas `STATUS` são identificadas pela posição (a que segue `60 DIAS` e a que segue `30 DIAS`).
- Cliente é localizado por CPF/CNPJ (ou nome, se não houver documento); apólice por seguradora + número.
  Registros existentes são atualizados — pode reimportar a planilha sem duplicar.
- Seguradoras e corretoras novas são cadastradas automaticamente.
- Linhas com erro são ignoradas individualmente e listadas no resultado.
- Botão “Baixar modelo” gera uma planilha de exemplo.

## Cadastro automático pelo CNPJ (Comprovante de Inscrição e de Situação Cadastral)

No formulário **Novo cliente / Editar**, digite o CNPJ e clique em **Buscar na Receita** (em cliente novo a busca
é automática ao completar os 14 dígitos). São preenchidos: razão social, nome fantasia, inscrição estadual, CNAE,
descrição CNAE, endereço, número, complemento, bairro, cidade, UF, CEP, e-mail e o QSA (sócios) nas observações.
Se a situação cadastral não for ATIVA, o cliente é marcado como inativo.

O site da Receita exige captcha, então o backend (`GET /api/cnpj/{cnpj}`) consulta APIs públicas que espelham a base
oficial, nesta ordem: **CNPJ.ws** (única que traz Inscrição Estadual) → **BrasilAPI** → **ReceitaWS**.
O servidor do backend precisa de acesso à internet (publica.cnpj.ws, brasilapi.com.br, receitaws.com.br).
CNPJ.ws e ReceitaWS limitam a 3 consultas por minuto; acima disso o sistema usa a BrasilAPI automaticamente.
CPF não tem consulta pública gratuita — preencha manualmente.

## Estrutura

```
backend/app/
  models.py            tabelas (clientes, contatos, telefones, apólices, corretoras da apólice,
                       endossos, parcelas, cotações, movimentações, seguradoras, corretoras)
  routers/dashboard.py indicadores do Dashboard Frota
  routers/clientes.py  lista/filtros/KPIs, cadastro e contatos
  routers/apolices.py  apólices, comissões, endossos, parcelas, cotações, movimentações
  routers/importacao.py upload da planilha e modelo
  services/            regras de renovação e importador
frontend/src/
  components/          layout com menu lateral e componentes de UI
  pages/DashboardFrota.tsx
  pages/Clientes.tsx   + clientes/ (Central do cliente: abas Cliente e Apólice, importação, formulário)
```
