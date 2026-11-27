import { useCallback, useEffect, useState, type FormEvent } from "react";
import { api } from "../../lib/api";
import { data, hojeISO, moeda, sinal } from "../../lib/format";
import type { Apolice, ApoliceInput, Cliente, Corretora, Endosso, EndossoInput, Seguradora } from "../../lib/types";
import { Badge, Empty, ErrorBox, MoneyInput } from "../../components/ui";

const STATUS_RENOV = ["", "EM COTAÇÃO", "AGUARDANDO CLIENTE", "PROPOSTA ENVIADA", "RENOVADA", "PERDIDA", "NÃO RENOVADA"];

function apoliceVazia(): ApoliceInput {
  const hoje = hojeISO();
  const fim = new Date();
  fim.setFullYear(fim.getFullYear() + 1);
  return {
    seguradora_id: 0, ramo: "Frota", numero: "", inicio_vigencia: hoje, fim_vigencia: fim.toISOString().slice(0, 10),
    qtde_itens: 0, premio_total: 0, premio_liquido: 0, observacoes: "", cancelada: false, status_renovacao: "",
    corretoras: [],
  };
}

const statusTom = (s: string) => (s === "Ativa" ? "ok" : s === "Cancelada" ? "critico" : s === "Vencida" ? "atencao" : "neutro");

export default function AbaApolice({ cliente }: { cliente: Cliente }) {
  const [apolices, setApolices] = useState<Apolice[]>([]);
  const [selecionada, setSelecionada] = useState<number | "nova" | null>(null);
  const [seguradoras, setSeguradoras] = useState<Seguradora[]>([]);
  const [corretoras, setCorretoras] = useState<Corretora[]>([]);
  const [ramos, setRamos] = useState<string[]>([]);

  const carregar = useCallback(async (manter?: number) => {
    const lista = await api.apolices(cliente.id);
    setApolices(lista);
    setSelecionada((atual) => manter ?? (atual === "nova" ? atual : atual ?? lista[0]?.id ?? null));
  }, [cliente.id]);

  useEffect(() => {
    carregar();
    api.seguradoras().then(setSeguradoras);
    api.corretoras().then(setCorretoras);
    api.ramos().then(setRamos);
  }, [carregar]);

  const atual = typeof selecionada === "number" ? apolices.find((a) => a.id === selecionada) ?? null : null;

  return (
    <div className="central-grid three">
      <section className="card panel inner">
        <div className="panel-head">
          <div>
            <h2 className="h2-sm">Apólices do cliente</h2>
            <p className="muted">Relação das apólices vinculadas ao cliente selecionado.</p>
          </div>
        </div>
        <div><button className="btn btn-outline" onClick={() => setSelecionada("nova")}>Nova apólice</button></div>
        <div className="scroll-col">
          {apolices.length === 0 && selecionada !== "nova" ? <Empty>Nenhuma apólice cadastrada.</Empty> : apolices.map((a) => (
            <button key={a.id} className={`apolice-card ${selecionada === a.id ? "ativo" : ""}`} onClick={() => setSelecionada(a.id)}>
              <div className="apolice-card-top">
                <strong>{a.seguradora_nome} • {a.ramo}</strong>
                <Badge tom={statusTom(a.status)}>{a.status}</Badge>
              </div>
              <div className="sub">Apólice {a.numero}</div>
              <div className="apolice-card-grid">
                <span><b>Início:</b> {data(a.inicio_vigencia)}</span>
                <span><b>Fim:</b> {data(a.fim_vigencia)}</span>
                <span><b>Qtde itens:</b> {a.itens_atuais}</span>
                <span><b>Prêmio total:</b> {moeda(a.premio_total)}</span>
                <span><b>Prêmio líq.:</b> {moeda(a.premio_liquido)}</span>
                <span><b>Endossos:</b> {a.total_endossos}</span>
              </div>
            </button>
          ))}
        </div>
      </section>

      <section className="card panel inner">
        <div className="panel-head">
          <div>
            <h2 className="h2-sm">Dados da apólice</h2>
            <p className="muted">Informações principais da apólice selecionada e ações vinculadas.</p>
          </div>
        </div>
        {selecionada === null ? (
          <Empty>Selecione uma apólice ou clique em “Nova apólice”.</Empty>
        ) : (
          <ApoliceForm
            key={selecionada}
            clienteId={cliente.id}
            apolice={atual}
            seguradoras={seguradoras}
            corretoras={corretoras}
            ramos={ramos}
            onSalvo={(a) => carregar(a.id)}
            onExcluido={() => { setSelecionada(null); carregar(); }}
          />
        )}
      </section>

      <section className="card panel inner">
        <div className="panel-head">
          <div>
            <h2 className="h2-sm">Endossos da apólice</h2>
            <p className="muted">Relação do(s) endosso(s) vinculados à apólice selecionada.</p>
          </div>
        </div>
        {atual ? <Endossos key={atual.id} apolice={atual} onAlterado={() => carregar(atual.id)} /> : <Empty>Salve ou selecione uma apólice para lançar endossos.</Empty>}
      </section>
    </div>
  );
}

function ApoliceForm(props: {
  clienteId: number;
  apolice: Apolice | null;
  seguradoras: Seguradora[];
  corretoras: Corretora[];
  ramos: string[];
  onSalvo: (a: Apolice) => void;
  onExcluido: () => void;
}) {
  const a = props.apolice;
  const [form, setForm] = useState<ApoliceInput>(() =>
    a
      ? {
          seguradora_id: a.seguradora_id, ramo: a.ramo, numero: a.numero, inicio_vigencia: a.inicio_vigencia ?? "",
          fim_vigencia: a.fim_vigencia ?? "", qtde_itens: a.qtde_itens, premio_total: Number(a.premio_total),
          premio_liquido: Number(a.premio_liquido), observacoes: a.observacoes ?? "", cancelada: a.cancelada,
          status_renovacao: a.status_renovacao ?? "",
          corretoras: a.corretoras.map((c) => ({ ...c, comissao_percentual: Number(c.comissao_percentual), comissao_valor: Number(c.comissao_valor) })),
        }
      : apoliceVazia(),
  );
  const [erro, setErro] = useState("");
  const [ok, setOk] = useState("");
  const [salvando, setSalvando] = useState(false);

  const set = <K extends keyof ApoliceInput>(k: K, v: ApoliceInput[K]) => setForm((f) => ({ ...f, [k]: v }));

  // Comissão em R$ = % sobre o prêmio líquido
  const recalcular = (corretoras: ApoliceInput["corretoras"], liquido: number) =>
    corretoras.map((c) => ({ ...c, comissao_valor: Math.round(liquido * c.comissao_percentual) / 100 }));

  const setCorretora = (i: number, patch: Partial<ApoliceInput["corretoras"][number]>) =>
    setForm((f) => {
      let lista = f.corretoras.map((c, j) => (j === i ? { ...c, ...patch } : patch.principal ? { ...c, principal: false } : c));
      if (patch.comissao_percentual !== undefined) lista = recalcular(lista, f.premio_liquido);
      return { ...f, corretoras: lista };
    });

  const salvar = async (e: FormEvent) => {
    e.preventDefault();
    setErro(""); setOk("");
    if (!form.seguradora_id) return setErro("Selecione a seguradora.");
    if (!form.numero.trim()) return setErro("Informe o número da apólice.");
    if (!form.inicio_vigencia || !form.fim_vigencia) return setErro("Informe início e fim da vigência.");
    if (form.corretoras.some((c) => !c.corretora_id)) return setErro("Selecione a corretora em todas as linhas de comissão.");
    setSalvando(true);
    try {
      const dados = { ...form, status_renovacao: form.status_renovacao || null, observacoes: form.observacoes || null };
      const salvo = a ? await api.atualizarApolice(a.id, dados) : await api.criarApolice(props.clienteId, dados);
      setOk("Apólice salva com sucesso.");
      props.onSalvo(salvo);
    } catch (err) {
      setErro((err as Error).message);
    } finally {
      setSalvando(false);
    }
  };

  const excluir = async () => {
    if (!a || !confirm(`Excluir a apólice ${a.numero}? Endossos e parcelas vinculados também serão excluídos.`)) return;
    await api.excluirApolice(a.id);
    props.onExcluido();
  };

  return (
    <form className="apolice-form" onSubmit={salvar}>
      <div className="scroll-col">
        <p className="sub">Campos com * são obrigatórios.</p>
        {erro && <ErrorBox msg={erro} />}
        {ok && <div className="alert alert-ok">{ok}</div>}
        <div className="form-grid">
          <label className="field"><span>Seguradora *</span>
            <select className="input" value={form.seguradora_id || ""} onChange={(e) => set("seguradora_id", Number(e.target.value))}>
              <option value="">Selecione</option>
              {props.seguradoras.map((s) => <option key={s.id} value={s.id}>{s.nome}</option>)}
            </select></label>
          <label className="field"><span>Ramo *</span>
            <select className="input" value={form.ramo} onChange={(e) => set("ramo", e.target.value)}>
              {props.ramos.map((r) => <option key={r}>{r}</option>)}
            </select></label>
          <label className="field"><span>Nº Apólice *</span>
            <input className="input" value={form.numero} onChange={(e) => set("numero", e.target.value)} /></label>
        </div>

        <div className="subcard">
          <div className="subcard-head">
            <div>
              <strong>Corretoras / Comissões da apólice</strong>
              <div className="sub">Informe a corretora participante. A comissão em R$ é calculada sobre o Prêmio líquido R$.</div>
            </div>
            <button type="button" className="btn btn-outline btn-sm"
              onClick={() => set("corretoras", [...form.corretoras, { corretora_id: 0, comissao_percentual: 0, comissao_valor: 0, principal: form.corretoras.length === 0 }])}>
              + Adicionar corretora
            </button>
          </div>
          {form.corretoras.length === 0 && <div className="sub">Nenhuma corretora vinculada.</div>}
          {form.corretoras.map((c, i) => (
            <div key={i} className="corretora-row">
              <div className="form-grid">
                <label className="field"><span>Corretora</span>
                  <select className="input" value={c.corretora_id || ""} onChange={(e) => setCorretora(i, { corretora_id: Number(e.target.value) })}>
                    <option value="">Selecione</option>
                    {props.corretoras.map((x) => <option key={x.id} value={x.id}>{x.nome}</option>)}
                  </select></label>
                <label className="field"><span>Comissão %</span>
                  <input className="input" type="number" min={0} max={100} step="0.01" value={c.comissao_percentual}
                    onChange={(e) => setCorretora(i, { comissao_percentual: Number(e.target.value) })} /></label>
                <label className="field"><span>Comissão R$</span>
                  <MoneyInput value={c.comissao_valor} onChange={(v) => setCorretora(i, { comissao_valor: v })} /></label>
              </div>
              <div className="row-end">
                <label className="check"><input type="checkbox" checked={c.principal} onChange={(e) => setCorretora(i, { principal: e.target.checked })} />Principal</label>
                <button type="button" className="btn btn-ghost btn-xs" onClick={() => set("corretoras", form.corretoras.filter((_, j) => j !== i))}>Remover</button>
              </div>
            </div>
          ))}
        </div>

        <div className="form-grid">
          <label className="field"><span>Início da vigência *</span>
            <input className="input" type="date" value={form.inicio_vigencia} onChange={(e) => set("inicio_vigencia", e.target.value)} /></label>
          <label className="field"><span>Fim da vigência *</span>
            <input className="input" type="date" value={form.fim_vigencia} onChange={(e) => set("fim_vigencia", e.target.value)} /></label>
          <label className="field"><span>Qtde itens</span>
            <input className="input right" type="number" min={0} value={form.qtde_itens} onChange={(e) => set("qtde_itens", Number(e.target.value))} /></label>
          <label className="field"><span>Prêmio total R$</span>
            <MoneyInput value={form.premio_total} onChange={(v) => set("premio_total", v)} /></label>
          <label className="field"><span>Prêmio líquido R$</span>
            <MoneyInput value={form.premio_liquido} onChange={(v) => setForm((f) => ({ ...f, premio_liquido: v, corretoras: recalcular(f.corretoras, v) }))} /></label>
          <label className="field"><span>Status renovação</span>
            <select className="input" value={form.status_renovacao ?? ""} onChange={(e) => set("status_renovacao", e.target.value)}>
              {Array.from(new Set([...STATUS_RENOV, form.status_renovacao ?? ""])).map((s) => <option key={s} value={s}>{s || "—"}</option>)}
            </select></label>
        </div>

        {a && (a.status_60 || a.status_30) && (
          <div className="renov-info">
            <div><span>60 dias</span><strong>{data(a.data_60)}</strong><Badge>{a.status_60 || "-"}</Badge></div>
            <div><span>30 dias</span><strong>{data(a.data_30)}</strong><Badge>{a.status_30 || "-"}</Badge></div>
          </div>
        )}

        <label className="field"><span>Observações</span>
          <textarea className="input" rows={4} value={form.observacoes ?? ""} onChange={(e) => set("observacoes", e.target.value)} /></label>
        <label className="check"><input type="checkbox" checked={form.cancelada} onChange={(e) => set("cancelada", e.target.checked)} />Apólice cancelada</label>
      </div>
      <div className="form-actions">
        {a && <button type="button" className="btn btn-ghost txt-critico" onClick={excluir}>Excluir</button>}
        <span style={{ flex: 1 }} />
        <button className="btn btn-primary" disabled={salvando}>{salvando ? "Salvando…" : a ? "Salvar alterações" : "Cadastrar apólice"}</button>
      </div>
    </form>
  );
}

const endossoVazio = (): EndossoInput => ({ numero: "", data: hojeISO(), itens_incluidos: 0, itens_excluidos: 0, premio: 0, descricao: "" });

function Endossos({ apolice, onAlterado }: { apolice: Apolice; onAlterado: () => void }) {
  const [lista, setLista] = useState<Endosso[]>([]);
  const [form, setForm] = useState<EndossoInput | null>(null);
  const [editId, setEditId] = useState<number | null>(null);
  const [erro, setErro] = useState("");

  const carregar = useCallback(() => { api.endossos(apolice.id).then(setLista); }, [apolice.id]);
  useEffect(carregar, [carregar]);

  const salvar = async (e: FormEvent) => {
    e.preventDefault();
    if (!form) return;
    setErro("");
    try {
      const dados = { ...form, numero: form.numero?.trim() || null };
      if (editId) await api.atualizarEndosso(editId, dados);
      else await api.criarEndosso(apolice.id, dados);
      setForm(null); setEditId(null);
      carregar(); onAlterado();
    } catch (err) {
      setErro((err as Error).message);
    }
  };

  const excluir = async (en: Endosso) => {
    if (!confirm("Excluir este endosso?")) return;
    await api.excluirEndosso(en.id);
    carregar(); onAlterado();
  };

  return (
    <>
      <div><button className="btn btn-outline btn-sm" onClick={() => { setEditId(null); setForm(endossoVazio()); }}>Novo endosso</button></div>
      {form && (
        <form className="contato-form" onSubmit={salvar}>
          {erro && <ErrorBox msg={erro} />}
          <div className="form-grid">
            <label className="field"><span>Nº endosso</span>
              <input className="input" value={form.numero ?? ""} placeholder="Sem número" onChange={(e) => setForm({ ...form, numero: e.target.value })} /></label>
            <label className="field"><span>Data *</span>
              <input className="input" type="date" required value={form.data} onChange={(e) => setForm({ ...form, data: e.target.value })} /></label>
            <label className="field"><span>Itens incluídos</span>
              <input className="input" type="number" min={0} value={form.itens_incluidos} onChange={(e) => setForm({ ...form, itens_incluidos: Number(e.target.value) })} /></label>
            <label className="field"><span>Itens excluídos</span>
              <input className="input" type="number" min={0} value={form.itens_excluidos} onChange={(e) => setForm({ ...form, itens_excluidos: Number(e.target.value) })} /></label>
            <label className="field span-2"><span>Prêmio R$</span>
              <MoneyInput value={form.premio} onChange={(v) => setForm({ ...form, premio: v })} /></label>
          </div>
          <label className="field"><span>Descrição</span>
            <textarea className="input" rows={2} value={form.descricao ?? ""} onChange={(e) => setForm({ ...form, descricao: e.target.value })} /></label>
          <div className="row-end">
            <button type="button" className="btn btn-outline btn-sm" onClick={() => setForm(null)}>Cancelar</button>
            <button className="btn btn-primary btn-sm">{editId ? "Salvar" : "Lançar endosso"}</button>
          </div>
        </form>
      )}
      <div className="scroll-col">
        {lista.length === 0 && !form ? <Empty>Nenhum endosso lançado.</Empty> : lista.map((en) => {
          const liquido = en.itens_incluidos - en.itens_excluidos;
          return (
            <div key={en.id} className="endosso-card">
              <div className="endosso-top">
                <div>
                  <strong>{en.numero ? `Endosso ${en.numero}` : "Endosso sem número"}</strong>
                  <div className="sub">Movimento de itens: +{en.itens_incluidos}, -{en.itens_excluidos}</div>
                </div>
                <span className={`pill-num ${liquido > 0 ? "pos" : liquido < 0 ? "neg" : ""}`}>{sinal(liquido)}</span>
              </div>
              <div className="endosso-meta">
                <span><b>Data:</b> {data(en.data)}</span>
                <span><b>Prêmio:</b> {moeda(en.premio)}</span>
              </div>
              {en.descricao && <div className="sub">{en.descricao}</div>}
              <div className="row-end">
                <button className="btn btn-ghost btn-xs" onClick={() => {
                  setEditId(en.id);
                  setForm({ numero: en.numero ?? "", data: en.data, itens_incluidos: en.itens_incluidos, itens_excluidos: en.itens_excluidos, premio: Number(en.premio), descricao: en.descricao ?? "" });
                }}>Editar</button>
                <button className="btn btn-ghost btn-xs txt-critico" onClick={() => excluir(en)}>Excluir</button>
              </div>
            </div>
          );
        })}
      </div>
    </>
  );
}
