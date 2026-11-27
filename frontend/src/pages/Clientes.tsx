import { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api, type FiltrosClientes } from "../lib/api";
import { data } from "../lib/format";
import type { ClienteListResponse, Corretora, Seguradora } from "../lib/types";
import { Badge, Empty, ErrorBox, Kpi, Loading, PageHeader } from "../components/ui";
import Icon from "../components/Icon";
import CentralCliente from "./clientes/CentralCliente";
import ClienteFormModal from "./clientes/ClienteFormModal";
import ImportarPlanilhaModal from "./clientes/ImportarPlanilhaModal";

const POR_PAGINA = 50;
const filtrosIniciais = { busca: "", seguradora_id: "", ramo: "", corretora_id: "", incluir_inativos: false };

type Ordem = "nome" | "contato" | "apolices" | "vencimento";

export default function Clientes() {
  const [params, setParams] = useSearchParams();
  const [filtros, setFiltros] = useState(filtrosIniciais);
  const [buscaDebounced, setBuscaDebounced] = useState("");
  const [ordem, setOrdem] = useState<{ campo: Ordem; dir: "asc" | "desc" }>({ campo: "nome", dir: "asc" });
  const [pagina, setPagina] = useState(1);
  const [dados, setDados] = useState<ClienteListResponse | null>(null);
  const [carregando, setCarregando] = useState(false);
  const [erro, setErro] = useState("");
  const [seguradoras, setSeguradoras] = useState<Seguradora[]>([]);
  const [corretoras, setCorretoras] = useState<Corretora[]>([]);
  const [ramos, setRamos] = useState<string[]>([]);
  const [novoAberto, setNovoAberto] = useState(false);
  const [importarAberto, setImportarAberto] = useState(false);
  const [clienteAberto, setClienteAberto] = useState<number | null>(() => Number(params.get("abrir")) || null);
  const reqId = useRef(0);

  useEffect(() => {
    api.seguradoras().then(setSeguradoras).catch(() => {});
    api.corretoras().then(setCorretoras).catch(() => {});
    api.ramos().then(setRamos).catch(() => {});
  }, []);

  useEffect(() => {
    const t = setTimeout(() => setBuscaDebounced(filtros.busca), 300);
    return () => clearTimeout(t);
  }, [filtros.busca]);

  const carregar = useCallback(() => {
    const id = ++reqId.current;
    const f: FiltrosClientes = {
      ...filtros,
      busca: buscaDebounced,
      ordem: ordem.campo,
      direcao: ordem.dir,
      pagina,
      por_pagina: POR_PAGINA,
    };
    setCarregando(true);
    api.clientes(f)
      .then((r) => { if (id === reqId.current) { setDados(r); setErro(""); } })
      .catch((e) => id === reqId.current && setErro(e.message))
      .finally(() => id === reqId.current && setCarregando(false));
  }, [buscaDebounced, filtros.seguradora_id, filtros.ramo, filtros.corretora_id, filtros.incluir_inativos, ordem, pagina]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(carregar, [carregar]);
  useEffect(() => setPagina(1), [buscaDebounced, filtros.seguradora_id, filtros.ramo, filtros.corretora_id, filtros.incluir_inativos]);

  const set = <K extends keyof typeof filtros>(k: K, v: (typeof filtros)[K]) => setFiltros((f) => ({ ...f, [k]: v }));

  const ordenar = (campo: Ordem) =>
    setOrdem((o) => ({ campo, dir: o.campo === campo && o.dir === "asc" ? "desc" : "asc" }));
  const seta = (campo: Ordem) => (ordem.campo === campo ? (ordem.dir === "asc" ? "↑" : "↓") : "↕");

  const abrir = (id: number) => setClienteAberto(id);
  const fecharCentral = () => {
    setClienteAberto(null);
    if (params.has("abrir")) { params.delete("abrir"); setParams(params, { replace: true }); }
    carregar();
  };

  const totalPaginas = dados ? Math.max(1, Math.ceil(dados.total / POR_PAGINA)) : 1;

  return (
    <div className="page">
      <PageHeader
        trilha="Ramos / Frota"
        titulo="Clientes"
        descricao="Gestão de clientes do ramo Frota com leitura real do banco de dados."
        acoes={
          <>
            <button className="btn btn-primary" onClick={() => setNovoAberto(true)}>Novo cliente</button>
            <button className="btn btn-outline" onClick={carregar} disabled={carregando}>
              {carregando ? "Atualizando…" : "Atualizar"}
            </button>
            <button className="btn btn-outline" onClick={() => setImportarAberto(true)}>
              <Icon name="upload" size={15} /> Anexar planilha
            </button>
          </>
        }
      />

      <div className="kpi-grid">
        <Kpi rotulo="Clientes" valor={dados?.kpis.clientes ?? "–"} detalhe="Base principal de segurados cadastrados" />
        <Kpi rotulo="Apólices" valor={dados?.kpis.apolices ?? "–"} detalhe="Apólices vinculadas aos clientes" />
        <Kpi rotulo="Endossos" valor={dados?.kpis.endossos ?? "–"} detalhe="Movimentações registradas dentro das apólices" />
        <Kpi rotulo="Vencimentos próximos" valor={dados?.kpis.vencimentos_proximos ?? "–"} detalhe="Apólices com renovação em janela curta" />
      </div>

      <section className="card panel flush">
        <div className="panel-head padded">
          <div>
            <h2 className="h2-sm">Lista de clientes</h2>
            <p className="muted">Localize o cliente principal. Ao clicar em abrir, o cadastro será exibido em uma janela.</p>
          </div>
        </div>

        <div className="filters">
          <label className="field grow-2">
            <span>Buscar cliente</span>
            <input className="input" placeholder="Nome do segurado, CPF/CNPJ, contato, e-mail ou apólice"
              value={filtros.busca} onChange={(e) => set("busca", e.target.value)} />
          </label>
          <label className="field">
            <span>Seguradora</span>
            <select className="input" value={filtros.seguradora_id} onChange={(e) => set("seguradora_id", e.target.value)}>
              <option value="">Todas</option>
              {seguradoras.map((s) => <option key={s.id} value={s.id}>{s.nome}</option>)}
            </select>
          </label>
          <label className="field">
            <span>Ramo</span>
            <select className="input" value={filtros.ramo} onChange={(e) => set("ramo", e.target.value)}>
              <option value="">Todos</option>
              {ramos.map((r) => <option key={r} value={r}>{r}</option>)}
            </select>
          </label>
          <label className="field">
            <span>Corretora</span>
            <select className="input" value={filtros.corretora_id} onChange={(e) => set("corretora_id", e.target.value)}>
              <option value="">Todas</option>
              {corretoras.map((c) => <option key={c.id} value={c.id}>{c.nome}</option>)}
            </select>
          </label>
          <label className="check">
            <input type="checkbox" checked={filtros.incluir_inativos} onChange={(e) => set("incluir_inativos", e.target.checked)} />
            Incluir inativos
          </label>
          <button className="btn btn-outline" onClick={() => setFiltros(filtrosIniciais)}>Limpar</button>
        </div>

        {erro && <div style={{ padding: 16 }}><ErrorBox msg={erro} /></div>}
        {!dados && !erro ? (
          <Loading />
        ) : dados && dados.items.length === 0 ? (
          <Empty>Nenhum cliente encontrado com os filtros atuais.</Empty>
        ) : dados && (
          <div className="table-wrap">
            <table className="table table-clientes">
              <thead>
                <tr>
                  <th><button className="th-sort" onClick={() => ordenar("nome")}>Cliente <span>{seta("nome")}</span></button></th>
                  <th><button className="th-sort" onClick={() => ordenar("contato")}>Contato faturamento <span>{seta("contato")}</span></button></th>
                  <th><button className="th-sort" onClick={() => ordenar("apolices")}>Total apólices <span>{seta("apolices")}</span></button></th>
                  <th><button className="th-sort" onClick={() => ordenar("vencimento")}>Próximo vencimento <span>{seta("vencimento")}</span></button></th>
                  <th>Ação</th>
                </tr>
              </thead>
              <tbody>
                {dados.items.map((c) => (
                  <tr key={c.id} className={c.ativo ? "" : "inativo"}>
                    <td>
                      <div className="strong">{c.nome}{!c.ativo && <Badge tom="neutro">Inativo</Badge>}</div>
                      <div className="sub">{c.fantasia || "-"}</div>
                      <div className="tags">{c.ramos.map((r) => <span key={r} className="tag">{r}</span>)}</div>
                      <div className="sub">CPF / CNPJ: {c.cpf_cnpj || "-"}</div>
                    </td>
                    <td>
                      <div className="strong">{c.contato_faturamento.nome || "Faturamento"}</div>
                      {c.contato_faturamento.telefone
                        ? <a className="sub link" href={`tel:${c.contato_faturamento.telefone.replace(/\D/g, "")}`}>{c.contato_faturamento.telefone}</a>
                        : <div className="sub">-</div>}
                    </td>
                    <td>
                      <Badge tom={c.total_apolices ? "ok" : "neutro"}>
                        {c.total_apolices} {c.total_apolices === 1 ? "apólice" : "apólices"}
                      </Badge>
                    </td>
                    <td className="strong">{data(c.proximo_vencimento)}</td>
                    <td><button className="btn btn-outline btn-sm" onClick={() => abrir(c.id)}>Abrir</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {dados && dados.total > POR_PAGINA && (
          <div className="pager">
            <span className="sub">{dados.total} clientes · página {pagina} de {totalPaginas}</span>
            <div className="pager-btns">
              <button className="btn btn-outline btn-sm" disabled={pagina <= 1} onClick={() => setPagina(pagina - 1)}>Anterior</button>
              <button className="btn btn-outline btn-sm" disabled={pagina >= totalPaginas} onClick={() => setPagina(pagina + 1)}>Próxima</button>
            </div>
          </div>
        )}
      </section>

      {clienteAberto && <CentralCliente clienteId={clienteAberto} onFechar={fecharCentral} />}
      <ClienteFormModal
        aberto={novoAberto}
        onFechar={() => setNovoAberto(false)}
        onSalvo={(c) => { setNovoAberto(false); carregar(); abrir(c.id); }}
      />
      <ImportarPlanilhaModal aberto={importarAberto} onFechar={() => setImportarAberto(false)} onImportado={carregar} />
    </div>
  );
}
