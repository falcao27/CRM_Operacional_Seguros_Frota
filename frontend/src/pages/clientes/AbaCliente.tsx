import { useCallback, useEffect, useState, type FormEvent } from "react";
import { api } from "../../lib/api";
import type { Cliente, Contato, ContatoInput, Telefone } from "../../lib/types";
import { Badge, Empty, ErrorBox } from "../../components/ui";
import ClienteFormModal from "./ClienteFormModal";

const TIPOS_CONTATO = ["Faturamento", "Comercial", "Sinistro", "Financeiro", "Geral"];
const TIPOS_TEL = ["Celular", "WhatsApp", "Fixo"];

export default function AbaCliente({ cliente, onAtualizado }: { cliente: Cliente; onAtualizado: (c: Cliente) => void }) {
  const [editando, setEditando] = useState(false);

  const endereco = [cliente.logradouro, cliente.numero, cliente.complemento, cliente.bairro].filter(Boolean).join(" • ");
  const linhas: [string, string | null | undefined, string?, (string | null | undefined)?][] = [
    ["Fantasia", cliente.fantasia],
    ["CPF/CNPJ", cliente.cpf_cnpj, "IE", cliente.ie],
    ["Setores", cliente.setores?.split(",").join(", "), "CNAE", cliente.cnae],
    ["Descrição CNAE", cliente.descricao_cnae],
    ["Endereço", endereco],
    ["Cidade/UF", [cliente.cidade, cliente.uf].filter(Boolean).join(" - "), "CEP", cliente.cep],
    ["E-mail", cliente.email],
    ["Situação", cliente.ativo ? "Ativo" : "Inativo"],
    ["Observações", cliente.observacoes],
  ];

  return (
    <div className="central-grid two">
      <section className="card panel inner">
        <div className="panel-head">
          <div>
            <h2 className="h2-sm">Dados do cliente</h2>
            <p className="muted">Informações principais do cadastro do cliente selecionado.</p>
          </div>
        </div>
        <div className="row-end">
          <button className="btn btn-outline" onClick={() => setEditando(true)}>Editar</button>
          <button className="btn btn-primary" onClick={() => window.print()}>Imprimir</button>
        </div>
        <div className="ficha print-area">
          <h3>{cliente.nome}</h3>
          <p className="muted">
            Visão cadastral consolidada do cliente, contemplando dados fiscais, identificação empresarial, endereço,
            situação cadastral e observações operacionais para consulta rápida.
          </p>
          <dl className="ficha-grid">
            {linhas.map(([r1, v1, r2, v2]) => (
              <div key={r1} className={`ficha-row ${r2 ? "dupla" : ""}`}>
                <dt>{r1}</dt><dd>{v1 || "-"}</dd>
                {r2 && <><dt>{r2}</dt><dd>{v2 || "-"}</dd></>}
              </div>
            ))}
          </dl>
        </div>
      </section>

      <Contatos clienteId={cliente.id} />

      <ClienteFormModal
        aberto={editando}
        cliente={cliente}
        onFechar={() => setEditando(false)}
        onSalvo={(c) => { setEditando(false); onAtualizado(c); }}
      />
    </div>
  );
}

const contatoVazio: ContatoInput = {
  nome: "", cargo: "", tipo: "Faturamento", email: "", principal: false, observacoes: "",
  telefones: [{ numero: "", tipo: "Celular", principal: true }],
};

function Contatos({ clienteId }: { clienteId: number }) {
  const [contatos, setContatos] = useState<Contato[]>([]);
  const [form, setForm] = useState<ContatoInput | null>(null);
  const [editId, setEditId] = useState<number | null>(null);
  const [erro, setErro] = useState("");

  const carregar = useCallback(() => {
    api.contatos(clienteId).then(setContatos).catch((e) => setErro(e.message));
  }, [clienteId]);
  useEffect(carregar, [carregar]);

  const novo = () => { setEditId(null); setForm(structuredClone(contatoVazio)); };
  const editar = (c: Contato) => {
    setEditId(c.id);
    setForm({
      nome: c.nome, cargo: c.cargo ?? "", tipo: c.tipo, email: c.email ?? "", principal: c.principal,
      observacoes: c.observacoes ?? "",
      telefones: c.telefones.length ? c.telefones.map((t) => ({ ...t })) : [{ numero: "", tipo: "Celular", principal: true }],
    });
  };

  const setTel = (i: number, patch: Partial<Telefone>) =>
    setForm((f) => f && {
      ...f,
      telefones: f.telefones.map((t, j) => (j === i ? { ...t, ...patch } : patch.principal ? { ...t, principal: false } : t)),
    });

  const salvar = async (e: FormEvent) => {
    e.preventDefault();
    if (!form) return;
    if (!form.nome.trim()) return setErro("Informe o nome do contato.");
    setErro("");
    const dados = { ...form, telefones: form.telefones.filter((t) => t.numero.trim()) };
    try {
      if (editId) await api.atualizarContato(editId, dados);
      else await api.criarContato(clienteId, dados);
      setForm(null);
      carregar();
    } catch (err) {
      setErro((err as Error).message);
    }
  };

  const excluir = async (c: Contato) => {
    if (!confirm(`Excluir o contato ${c.nome}?`)) return;
    await api.excluirContato(c.id);
    carregar();
  };

  return (
    <section className="card panel inner">
      <div className="panel-head">
        <div>
          <h2 className="h2-sm">Contatos do cliente</h2>
          <p className="muted">Contatos reais por pessoa, com vários telefones, observações e ordenação inteligente.</p>
        </div>
      </div>
      <div>
        <button className="btn btn-outline btn-sm" onClick={novo}>Novo contato</button>
      </div>
      {erro && <ErrorBox msg={erro} />}

      {form && (
        <form className="contato-form" onSubmit={salvar}>
          <div className="form-grid">
            <label className="field span-2"><span>Nome *</span>
              <input className="input" value={form.nome} onChange={(e) => setForm({ ...form, nome: e.target.value })} autoFocus /></label>
            <label className="field"><span>Tipo</span>
              <select className="input" value={form.tipo} onChange={(e) => setForm({ ...form, tipo: e.target.value })}>
                {TIPOS_CONTATO.map((t) => <option key={t}>{t}</option>)}
              </select></label>
            <label className="field"><span>Cargo</span>
              <input className="input" value={form.cargo ?? ""} onChange={(e) => setForm({ ...form, cargo: e.target.value })} /></label>
            <label className="field span-2"><span>E-mail</span>
              <input className="input" type="email" value={form.email ?? ""} onChange={(e) => setForm({ ...form, email: e.target.value })} /></label>
          </div>
          <div className="field"><span>Telefones</span></div>
          {form.telefones.map((t, i) => (
            <div key={i} className="tel-row">
              <input className="input" placeholder="(85) 90000-0000" value={t.numero} onChange={(e) => setTel(i, { numero: e.target.value })} />
              <select className="input" value={t.tipo} onChange={(e) => setTel(i, { tipo: e.target.value })}>
                {TIPOS_TEL.map((x) => <option key={x}>{x}</option>)}
              </select>
              <label className="check"><input type="radio" checked={t.principal} onChange={() => setTel(i, { principal: true })} />Principal</label>
              <button type="button" className="btn btn-ghost btn-xs" onClick={() => setForm({ ...form, telefones: form.telefones.filter((_, j) => j !== i) })}>Remover</button>
            </div>
          ))}
          <button type="button" className="btn btn-ghost btn-xs" onClick={() => setForm({ ...form, telefones: [...form.telefones, { numero: "", tipo: "Celular", principal: form.telefones.length === 0 }] })}>
            + Adicionar telefone
          </button>
          <label className="field"><span>Observações</span>
            <textarea className="input" rows={2} value={form.observacoes ?? ""} onChange={(e) => setForm({ ...form, observacoes: e.target.value })} /></label>
          <label className="check"><input type="checkbox" checked={form.principal} onChange={(e) => setForm({ ...form, principal: e.target.checked })} />Contato principal do cliente</label>
          <div className="row-end">
            <button type="button" className="btn btn-outline btn-sm" onClick={() => setForm(null)}>Cancelar</button>
            <button className="btn btn-primary btn-sm">{editId ? "Salvar contato" : "Adicionar contato"}</button>
          </div>
        </form>
      )}

      {contatos.length === 0 && !form ? (
        <Empty>Nenhum contato cadastrado.</Empty>
      ) : (
        <div className="list">
          {contatos.map((c) => (
            <div key={c.id} className="contato-card">
              <div className="contato-top">
                <div>
                  <div className="strong">{c.nome} {c.principal && <Badge tom="ok">Principal</Badge>}</div>
                  <div className="sub">{[c.tipo, c.cargo, c.email].filter(Boolean).join(" • ")}</div>
                </div>
                <div className="row-gap">
                  <button className="btn btn-ghost btn-xs" onClick={() => editar(c)}>Editar</button>
                  <button className="btn btn-ghost btn-xs txt-critico" onClick={() => excluir(c)}>Excluir</button>
                </div>
              </div>
              {c.telefones.length > 0 && (
                <div className="tels">
                  {c.telefones.map((t) => (
                    <a key={t.id} className={`tel ${t.principal ? "principal" : ""}`} href={t.tipo === "WhatsApp" ? `https://wa.me/55${t.numero.replace(/\D/g, "")}` : `tel:${t.numero.replace(/\D/g, "")}`} target="_blank" rel="noreferrer">
                      {t.tipo}: {t.numero}
                    </a>
                  ))}
                </div>
              )}
              {c.observacoes && <div className="sub">{c.observacoes}</div>}
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
