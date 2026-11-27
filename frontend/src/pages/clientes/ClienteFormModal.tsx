import { useEffect, useRef, useState, type FormEvent } from "react";
import { api } from "../../lib/api";
import { data, documento } from "../../lib/format";
import type { Cliente, ClienteInput, ConsultaCnpj } from "../../lib/types";
import { Badge, ErrorBox, Modal } from "../../components/ui";

const vazio: ClienteInput = {
  nome: "", fantasia: "", cpf_cnpj: "", ie: "", cnae: "", descricao_cnae: "", logradouro: "", numero: "",
  complemento: "", bairro: "", cidade: "", uf: "", cep: "", email: "", setores: "frota", observacoes: "", ativo: true,
};

/** Substitui (ou acrescenta) a linha "QSA: ..." nas observações. */
function mesclarQsa(obs: string | null, qsa: string | null): string {
  if (!qsa) return obs ?? "";
  const linhas = (obs ?? "").split("\n").filter((l) => l.trim() && !l.trim().startsWith("QSA:"));
  return [qsa, ...linhas].join("\n");
}

export default function ClienteFormModal(props: {
  aberto: boolean;
  cliente?: Cliente | null;
  onFechar: () => void;
  onSalvo: (c: Cliente) => void;
}) {
  const [form, setForm] = useState<ClienteInput>(vazio);
  const [erro, setErro] = useState("");
  const [salvando, setSalvando] = useState(false);
  const [consultando, setConsultando] = useState(false);
  const [consulta, setConsulta] = useState<ConsultaCnpj | null>(null);
  const [erroConsulta, setErroConsulta] = useState("");
  const ultimoAuto = useRef("");

  useEffect(() => {
    if (!props.aberto) return;
    setErro(""); setConsulta(null); setErroConsulta(""); ultimoAuto.current = "";
    if (props.cliente) {
      const { id: _id, ...resto } = props.cliente;
      void _id;
      setForm({ ...vazio, ...Object.fromEntries(Object.entries(resto).map(([k, v]) => [k, v ?? ""])) } as ClienteInput);
    } else setForm(vazio);
  }, [props.aberto, props.cliente]);

  const set = (k: keyof ClienteInput) => (e: { target: { value: string } }) => setForm((f) => ({ ...f, [k]: e.target.value }));

  const buscarReceita = async (cnpj = form.cpf_cnpj ?? "") => {
    const digitos = cnpj.replace(/\D/g, "");
    if (digitos.length !== 14) {
      setErroConsulta("Informe um CNPJ completo (14 dígitos). Para CPF a consulta automática não está disponível.");
      return;
    }
    setConsultando(true); setErroConsulta(""); setConsulta(null);
    try {
      const r = await api.consultarCnpj(digitos);
      setConsulta(r);
      setForm((f) => {
        const novo = { ...f };
        (Object.keys(r.dados) as (keyof ConsultaCnpj["dados"])[]).forEach((k) => {
          const v = r.dados[k];
          if (v) (novo as Record<string, unknown>)[k] = v;
        });
        novo.observacoes = mesclarQsa(f.observacoes, r.qsa);
        if (r.situacao && r.situacao !== "ATIVA") novo.ativo = false;
        return novo;
      });
    } catch (e) {
      setErroConsulta((e as Error).message);
    } finally {
      setConsultando(false);
    }
  };

  // Cliente novo: consulta sozinho quando o CNPJ fica completo
  const onDocumento = (valor: string) => {
    const fmt = documento(valor);
    setForm((f) => ({ ...f, cpf_cnpj: fmt }));
    const dig = fmt.replace(/\D/g, "");
    if (!props.cliente && dig.length === 14 && ultimoAuto.current !== dig) {
      ultimoAuto.current = dig;
      buscarReceita(dig);
    }
  };

  const salvar = async (e: FormEvent) => {
    e.preventDefault();
    if (!form.nome.trim()) return setErro("Informe o nome / razão social.");
    setSalvando(true);
    setErro("");
    const limpo = Object.fromEntries(
      Object.entries(form).map(([k, v]) => [k, typeof v === "string" && v.trim() === "" ? null : v]),
    ) as ClienteInput;
    try {
      const c = props.cliente ? await api.atualizarCliente(props.cliente.id, limpo) : await api.criarCliente(limpo);
      props.onSalvo(c);
    } catch (err) {
      setErro((err as Error).message);
    } finally {
      setSalvando(false);
    }
  };

  const campo = (k: keyof ClienteInput, rotulo: string, extra: { className?: string; placeholder?: string; maxLength?: number } = {}) => (
    <label className={`field ${extra.className ?? ""}`}>
      <span>{rotulo}</span>
      <input className="input" value={(form[k] as string) ?? ""} onChange={set(k)} placeholder={extra.placeholder} maxLength={extra.maxLength} />
    </label>
  );

  return (
    <Modal aberto={props.aberto} onFechar={props.onFechar} largura={820}>
      <form onSubmit={salvar}>
        <div className="modal-head">
          <div>
            <h2>{props.cliente ? "Editar cliente" : "Novo cliente"}</h2>
            <p className="muted">Digite o CNPJ para preencher automaticamente com o Comprovante de Inscrição e de Situação Cadastral.</p>
          </div>
          <button type="button" className="btn btn-outline" onClick={props.onFechar}>Fechar</button>
        </div>
        <div className="modal-body">
          {erro && <ErrorBox msg={erro} />}

          <div className="cnpj-box">
            <label className="field">
              <span>CPF/CNPJ</span>
              <input
                className="input"
                value={form.cpf_cnpj ?? ""}
                placeholder="00.000.000/0000-00"
                onChange={(e) => onDocumento(e.target.value)}
                onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); buscarReceita(); } }}
              />
            </label>
            <button type="button" className="btn btn-dark" onClick={() => buscarReceita()} disabled={consultando}>
              {consultando ? "Consultando Receita…" : "Buscar na Receita"}
            </button>
          </div>

          {erroConsulta && <ErrorBox msg={erroConsulta} />}
          {consulta && (
            <div className={`alert ${consulta.situacao === "ATIVA" ? "alert-ok" : "alert-erro"} consulta-info`}>
              <div>
                Situação cadastral: <Badge tom={consulta.situacao === "ATIVA" ? "ok" : "critico"}>{consulta.situacao ?? "—"}</Badge>
                {consulta.data_abertura && <> · Abertura: {data(consulta.data_abertura)}</>}
                {consulta.telefone && <> · Tel.: {consulta.telefone}</>}
              </div>
              <div className="sub">
                Dados preenchidos automaticamente (fonte: {consulta.fontes.join(" + ")}). Confira antes de salvar.
                {!consulta.dados.ie && " Inscrição estadual não retornada — preencha manualmente se houver."}
              </div>
            </div>
          )}

          <div className="form-grid">
            {campo("nome", "Razão social / Nome *", { className: "span-2" })}
            {campo("fantasia", "Nome fantasia")}
            {campo("ie", "Inscrição estadual")}
            {campo("cnae", "CNAE")}
            <label className="field">
              <span>Situação</span>
              <select className="input" value={form.ativo ? "1" : "0"} onChange={(e) => setForm((f) => ({ ...f, ativo: e.target.value === "1" }))}>
                <option value="1">Ativo</option>
                <option value="0">Inativo</option>
              </select>
            </label>
            {campo("descricao_cnae", "Descrição CNAE", { className: "span-3" })}
            {campo("logradouro", "Endereço", { className: "span-2" })}
            {campo("numero", "Número")}
            {campo("complemento", "Complemento")}
            {campo("bairro", "Bairro")}
            {campo("cidade", "Cidade")}
            {campo("uf", "UF", { maxLength: 2 })}
            {campo("cep", "CEP")}
            {campo("email", "E-mail")}
            {campo("setores", "Setores", { placeholder: "frota, vida", className: "span-3" })}
            <label className="field span-3">
              <span>Observações</span>
              <textarea className="input" rows={3} value={form.observacoes ?? ""} onChange={set("observacoes")} />
            </label>
          </div>
        </div>
        <div className="modal-foot">
          <button type="button" className="btn btn-outline" onClick={props.onFechar}>Cancelar</button>
          <button className="btn btn-primary" disabled={salvando}>{salvando ? "Salvando…" : "Salvar"}</button>
        </div>
      </form>
    </Modal>
  );
}
