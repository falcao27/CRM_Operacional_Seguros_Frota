import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import { data, moeda } from "../lib/format";
import type { DashboardFrota as Dados, ParcelaItem, Seguradora } from "../lib/types";
import { Badge, Empty, ErrorBox, faseTom, Kpi, Loading, Modal, PageHeader, Panel } from "../components/ui";

export default function DashboardFrota() {
  const [dados, setDados] = useState<Dados | null>(null);
  const [erro, setErro] = useState("");
  const [verTodas, setVerTodas] = useState(false);
  const [abaParcelas, setAbaParcelas] = useState<"pendentes" | "a_vencer">("pendentes");
  const [seguradoras, setSeguradoras] = useState<Seguradora[] | null>(null);
  const navigate = useNavigate();

  const carregar = useCallback(() => {
    api.dashboardFrota().then(setDados).catch((e) => setErro(e.message));
  }, []);
  useEffect(carregar, [carregar]);

  const abrirCliente = (id: number) => navigate(`/ramos/frota/clientes?abrir=${id}`);

  const marcarTrabalhada = async (apoliceId: number) => {
    await api.registrarMovimentacao(apoliceId, "Pendência tratada pelo dashboard");
    carregar();
  };

  const verSeguradoras = async () => setSeguradoras(await api.seguradoras());

  const header = (
    <PageHeader
      trilha="Ramos / Frota"
      titulo="Dashboard Frota"
      descricao="Visão executiva das renovações de frota, janelas operacionais, execução do dia e competitividade das seguradoras."
      acoes={
        <>
          <Link className="btn btn-outline" to="/renovacoes">Abrir funil</Link>
          <button className="btn btn-dark" onClick={verSeguradoras}>Ver seguradoras</button>
        </>
      }
    />
  );

  if (erro) return <div className="page">{header}<ErrorBox msg={`Não foi possível carregar o dashboard: ${erro}`} /></div>;
  if (!dados) return <div className="page">{header}<Loading /></div>;

  const { kpis, parcelas } = dados;
  const renovacoes = verTodas ? dados.proximas_renovacoes : dados.proximas_renovacoes.slice(0, 8);
  const maxRecusas = Math.max(1, ...dados.recusas.map((r) => r.recusas));
  const listaParcelas: ParcelaItem[] = abaParcelas === "pendentes" ? parcelas.lista_pendentes : parcelas.lista_a_vencer;

  return (
    <div className="page">
      {header}

      <div className="kpi-grid">
        <Kpi rotulo="Renovações do mês" valor={kpis.renovacoes_mes} detalhe="Vencimentos no mês corrente" />
        <Kpi rotulo="Janela 60 dias" valor={kpis.janela_60} detalhe="Clientes em início de cotação" />
        <Kpi rotulo="Janela 30 dias" valor={kpis.janela_30} detalhe="Clientes em fase curta" />
        <Kpi rotulo="Gerência" valor={kpis.gerencia} detalhe="Casos críticos próximos do vencimento" tom={kpis.gerencia ? "critico" : undefined} />
        <Kpi rotulo="Execução do dia" valor={`${kpis.execucao_pct}%`} detalhe={`${kpis.trabalhadas}/${kpis.carteira_ativa} renovações trabalhadas`} />
        <Kpi rotulo="Pendentes hoje" valor={kpis.pendentes_hoje} detalhe="Sem movimentação registrada no dia" />
        <Kpi rotulo="Status da manhã" valor={kpis.status_manha.label} detalhe={kpis.status_manha.detalhe} tom={kpis.status_manha.tom} />
        <Kpi rotulo="Seguradoras cadastradas" valor={kpis.seguradoras} detalhe="Base ativa de mercado" />
      </div>

      <div className="grid-main">
        <Panel
          titulo="Próximas renovações"
          descricao="Prioridades mais próximas dentro do ciclo de vencimento."
          acoes={
            dados.proximas_renovacoes.length > 8 && (
              <button className="btn btn-outline btn-sm" onClick={() => setVerTodas(!verTodas)}>
                {verTodas ? "Ver menos" : "Ver todas"}
              </button>
            )
          }
        >
          {renovacoes.length === 0 ? (
            <Empty>Nenhuma renovação nos próximos 60 dias.</Empty>
          ) : (
            <div className="table-wrap boxed">
              <table className="table">
                <thead>
                  <tr><th>Cliente</th><th>Seguradora</th><th>Vencimento</th><th>Dias</th><th>Status</th></tr>
                </thead>
                <tbody>
                  {renovacoes.map((r) => (
                    <tr key={r.apolice_id} className="clickable" onClick={() => abrirCliente(r.cliente_id)}>
                      <td>
                        <div className="strong">{r.cliente}</div>
                        <div className="sub">Apólice {r.apolice}</div>
                      </td>
                      <td>{r.seguradora}</td>
                      <td>{data(r.vencimento)}</td>
                      <td className="strong">{r.dias} dias</td>
                      <td><Badge tom={faseTom(r.fase)}>{r.fase}</Badge></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Panel>

        <div className="stack">
          <Panel titulo="Pendências do dia" descricao="Renovações ativas sem movimentação registrada hoje.">
            {dados.pendencias.length === 0 ? (
              <Empty>Tudo trabalhado hoje. 🎉</Empty>
            ) : (
              <div className="list">
                {dados.pendencias.slice(0, 5).map((p) => (
                  <div key={p.apolice_id} className="list-item">
                    <button className="link-reset" onClick={() => abrirCliente(p.cliente_id)}>
                      <div className="strong">{p.cliente}</div>
                      <div className="sub">{p.seguradora} • {p.dias} dias • {p.fase}</div>
                    </button>
                    <button className="btn btn-outline btn-xs" title="Registrar movimentação de hoje" onClick={() => marcarTrabalhada(p.apolice_id)}>
                      Trabalhada
                    </button>
                  </div>
                ))}
                {dados.pendencias.length > 5 && <div className="sub center">+{dados.pendencias.length - 5} pendência(s)</div>}
              </div>
            )}
          </Panel>

          <Panel titulo="Ranking de competitividade" descricao="Menor valor médio entre as seguradoras que responderam.">
            {dados.ranking.length === 0 ? (
              <Empty>Nenhuma cotação respondida ainda.</Empty>
            ) : (
              <div className="list">
                {dados.ranking.slice(0, 6).map((r) => (
                  <div key={r.seguradora} className="list-item">
                    <div>
                      <div className="strong">{r.posicao}º {r.seguradora}</div>
                      <div className="sub">{r.respostas} resposta{r.respostas > 1 ? "s" : ""}</div>
                    </div>
                    <strong>{moeda(r.media)}</strong>
                  </div>
                ))}
              </div>
            )}
          </Panel>
        </div>
      </div>

      <div className="grid-3">
        <Panel titulo="Parcelas" descricao={`Situação financeira das parcelas do ramo Frota · adimplência ${parcelas.adimplencia}%.`}>
          <div className="mini-kpis">
            <button className={`mini-kpi tom-critico ${abaParcelas === "pendentes" ? "ativo" : ""}`} onClick={() => setAbaParcelas("pendentes")}>
              <span>Pendentes</span>
              <strong>{parcelas.pendentes.quantidade}</strong>
              <small>{moeda(parcelas.pendentes.valor)}</small>
            </button>
            <div className="mini-kpi tom-ok">
              <span>Em dia</span>
              <strong>{parcelas.em_dia.quantidade}</strong>
              <small>{moeda(parcelas.em_dia.valor)}</small>
            </div>
            <button className={`mini-kpi tom-atencao ${abaParcelas === "a_vencer" ? "ativo" : ""}`} onClick={() => setAbaParcelas("a_vencer")}>
              <span>A vencer (30d)</span>
              <strong>{parcelas.a_vencer.quantidade}</strong>
              <small>{moeda(parcelas.a_vencer.valor)}</small>
            </button>
          </div>
          {listaParcelas.length === 0 ? (
            <Empty>{abaParcelas === "pendentes" ? "Nenhuma parcela em atraso." : "Nenhuma parcela a vencer nos próximos 30 dias."}</Empty>
          ) : (
            <div className="list compact">
              {listaParcelas.map((p) => (
                <div key={p.id} className="list-item clickable" onClick={() => abrirCliente(p.cliente_id)}>
                  <div>
                    <div className="strong">{p.cliente}</div>
                    <div className="sub">
                      {p.seguradora} • Apólice {p.apolice} • Parc. {p.parcela} • {data(p.vencimento)}
                    </div>
                  </div>
                  <div className="right">
                    <strong>{moeda(p.valor)}</strong>
                    <div className={`sub ${p.dias < 0 ? "txt-critico" : ""}`}>
                      {p.dias < 0 ? `${-p.dias} dias em atraso` : p.dias === 0 ? "vence hoje" : `em ${p.dias} dias`}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Panel>

        <Panel titulo="Recusas por seguradora" descricao="Cotações de renovação recusadas no ramo Frota.">
          {dados.recusas.length === 0 ? (
            <Empty>Nenhuma recusa registrada.</Empty>
          ) : (
            <div className="bars">
              {dados.recusas.slice(0, 8).map((r) => (
                <div key={r.seguradora} className="bar-row">
                  <div className="bar-head">
                    <strong>{r.seguradora}</strong>
                    <span>{r.recusas} de {r.cotacoes} · {r.taxa}%</span>
                  </div>
                  <div className="bar-track"><div className="bar-fill" style={{ width: `${(r.recusas / maxRecusas) * 100}%` }} /></div>
                  {r.principal_motivo && <div className="sub">Motivo principal: {r.principal_motivo}</div>}
                </div>
              ))}
            </div>
          )}
        </Panel>

        <Panel titulo="Leitura executiva" descricao="Resumo automático da operação do dia.">
          <div className="leitura">
            {dados.leitura_executiva.map((l, i) => (
              <div key={i} className={`leitura-item tom-${l.tom}`}>
                <span className="leitura-titulo">{l.titulo}</span>
                <p>{l.texto}</p>
              </div>
            ))}
          </div>
          <div className="sub" style={{ marginTop: 10 }}>
            Atualizado em {new Date(dados.gerado_em).toLocaleString("pt-BR")}
          </div>
        </Panel>
      </div>

      <Modal aberto={!!seguradoras} onFechar={() => setSeguradoras(null)} largura={560}>
        <div className="modal-head">
          <div>
            <h2>Seguradoras cadastradas</h2>
            <p className="muted">{seguradoras?.length ?? 0} seguradoras na base de mercado.</p>
          </div>
          <button className="btn btn-outline" onClick={() => setSeguradoras(null)}>Fechar</button>
        </div>
        <div className="modal-body">
          <div className="chips">
            {seguradoras?.map((s) => (
              <span key={s.id} className={`chip ${s.ativo ? "" : "chip-off"}`}>{s.nome}</span>
            ))}
          </div>
        </div>
      </Modal>
    </div>
  );
}
