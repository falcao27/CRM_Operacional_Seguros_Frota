import { useCallback, useEffect, useState } from "react";
import { api } from "../../lib/api";
import type { Cliente } from "../../lib/types";
import { ErrorBox, Loading, Modal } from "../../components/ui";
import AbaCliente from "./AbaCliente";
import AbaApolice from "./AbaApolice";

export default function CentralCliente({ clienteId, onFechar }: { clienteId: number; onFechar: () => void }) {
  const [aba, setAba] = useState<"cliente" | "apolice">("cliente");
  const [cliente, setCliente] = useState<Cliente | null>(null);
  const [erro, setErro] = useState("");

  const carregar = useCallback(() => {
    api.cliente(clienteId).then(setCliente).catch((e) => setErro(e.message));
  }, [clienteId]);
  useEffect(carregar, [carregar]);

  return (
    <Modal aberto onFechar={onFechar} largura={1280} className="modal-central">
      <div className="modal-head">
        <div>
          <h2>Central do cliente</h2>
          <p className="muted">
            Consulta e gestão do cadastro, apólices e endossos do cliente.
            {cliente && <> · <strong>{cliente.nome}</strong></>}
          </p>
        </div>
        <div className="header-actions">
          <button className={`btn btn-pill ${aba === "cliente" ? "ativo" : ""}`} onClick={() => setAba("cliente")}>Cliente</button>
          <button className={`btn btn-pill ${aba === "apolice" ? "ativo" : ""}`} onClick={() => setAba("apolice")}>Apólice</button>
          <button className="btn btn-outline" onClick={onFechar}>Fechar</button>
        </div>
      </div>
      <div className="modal-body central-body">
        {erro ? <ErrorBox msg={erro} /> : !cliente ? <Loading /> : aba === "cliente" ? (
          <AbaCliente cliente={cliente} onAtualizado={setCliente} />
        ) : (
          <AbaApolice cliente={cliente} />
        )}
      </div>
    </Modal>
  );
}
