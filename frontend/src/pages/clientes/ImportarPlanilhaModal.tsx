import { useRef, useState } from "react";
import { api } from "../../lib/api";
import type { ResultadoImportacao } from "../../lib/types";
import { ErrorBox, Modal } from "../../components/ui";

const COLUNAS = [
  "SEGURADORA", "CORRETORA", "APÓLICE", "CPF/CNPJ", "NOME DO CLIENTE", "INÍCIO VIGÊNCIA",
  "FIM VIGÊNCIA", "60 DIAS", "STATUS", "30 DIAS", "STATUS", "STATUS RENOV.",
];

export default function ImportarPlanilhaModal(props: { aberto: boolean; onFechar: () => void; onImportado: () => void }) {
  const [arquivo, setArquivo] = useState<File | null>(null);
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState("");
  const [resultado, setResultado] = useState<ResultadoImportacao | null>(null);
  const [arrastando, setArrastando] = useState(false);
  const input = useRef<HTMLInputElement>(null);

  const fechar = () => {
    setArquivo(null); setErro(""); setResultado(null);
    props.onFechar();
  };

  const escolher = (f: File | undefined | null) => {
    if (!f) return;
    if (!/\.(xlsx|xlsm|csv)$/i.test(f.name)) return setErro("Envie um arquivo .xlsx ou .csv.");
    setErro(""); setResultado(null); setArquivo(f);
  };

  const enviar = async () => {
    if (!arquivo) return;
    setEnviando(true); setErro("");
    try {
      const r = await api.importarPlanilha(arquivo);
      setResultado(r);
      props.onImportado();
    } catch (e) {
      setErro((e as Error).message);
    } finally {
      setEnviando(false);
    }
  };

  return (
    <Modal aberto={props.aberto} onFechar={fechar} largura={720}>
      <div className="modal-head">
        <div>
          <h2>Anexar planilha de clientes</h2>
          <p className="muted">Importa clientes e apólices da planilha da corretora. Registros existentes são atualizados (CPF/CNPJ e nº da apólice).</p>
        </div>
        <button className="btn btn-outline" onClick={fechar}>Fechar</button>
      </div>
      <div className="modal-body">
        <div className="chips" style={{ marginBottom: 14 }}>
          {COLUNAS.map((c, i) => <span key={i} className="chip">{c}</span>)}
        </div>

        <div
          className={`dropzone ${arrastando ? "over" : ""}`}
          onClick={() => input.current?.click()}
          onDragOver={(e) => { e.preventDefault(); setArrastando(true); }}
          onDragLeave={() => setArrastando(false)}
          onDrop={(e) => { e.preventDefault(); setArrastando(false); escolher(e.dataTransfer.files[0]); }}
        >
          <input ref={input} type="file" accept=".xlsx,.xlsm,.csv" hidden onChange={(e) => escolher(e.target.files?.[0])} />
          {arquivo ? (
            <><strong>{arquivo.name}</strong><span className="sub">{(arquivo.size / 1024).toFixed(0)} KB · clique para trocar</span></>
          ) : (
            <><strong>Arraste a planilha aqui ou clique para selecionar</strong><span className="sub">Formatos aceitos: .xlsx e .csv (separado por ; ou ,)</span></>
          )}
        </div>

        {erro && <ErrorBox msg={erro} />}

        {resultado && (
          <div className="import-result">
            <div className="mini-kpis four">
              <div className="mini-kpi"><span>Linhas lidas</span><strong>{resultado.linhas_lidas}</strong></div>
              <div className="mini-kpi tom-ok"><span>Clientes novos</span><strong>{resultado.clientes_criados}</strong><small>{resultado.clientes_atualizados} atualizados</small></div>
              <div className="mini-kpi tom-ok"><span>Apólices novas</span><strong>{resultado.apolices_criadas}</strong><small>{resultado.apolices_atualizadas} atualizadas</small></div>
              <div className={`mini-kpi ${resultado.ignoradas ? "tom-critico" : ""}`}><span>Ignoradas</span><strong>{resultado.ignoradas}</strong></div>
            </div>
            {(resultado.seguradoras_criadas > 0 || resultado.corretoras_criadas > 0) && (
              <p className="sub">{resultado.seguradoras_criadas} seguradora(s) e {resultado.corretoras_criadas} corretora(s) cadastradas automaticamente.</p>
            )}
            {resultado.erros.length > 0 && (
              <div className="erros-lista">
                {resultado.erros.slice(0, 50).map((e, i) => <div key={i}><strong>Linha {e.linha}:</strong> {e.mensagem}</div>)}
              </div>
            )}
          </div>
        )}
      </div>
      <div className="modal-foot">
        <a className="btn btn-outline" href={api.urlModeloPlanilha}>Baixar modelo</a>
        <span style={{ flex: 1 }} />
        <button className="btn btn-primary" disabled={!arquivo || enviando} onClick={enviar}>
          {enviando ? "Importando…" : "Importar planilha"}
        </button>
      </div>
    </Modal>
  );
}
