import { useEffect, type ReactNode } from "react";
import type { Tom } from "../lib/types";

export function PageHeader(props: { trilha: string; titulo: string; descricao: string; acoes?: ReactNode }) {
  return (
    <header className="card page-header">
      <div>
        <div className="crumb">{props.trilha}</div>
        <h1>{props.titulo}</h1>
        <p className="muted">{props.descricao}</p>
      </div>
      {props.acoes && <div className="header-actions">{props.acoes}</div>}
    </header>
  );
}

export function Kpi(props: { rotulo: string; valor: ReactNode; detalhe: string; tom?: Tom }) {
  return (
    <div className={`card kpi ${props.tom ? `tom-${props.tom}` : ""}`}>
      <span className="kpi-label">{props.rotulo}</span>
      <strong className="kpi-value">{props.valor}</strong>
      <span className="kpi-detail">{props.detalhe}</span>
    </div>
  );
}

export function Panel(props: { titulo: string; descricao?: string; acoes?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`card panel ${props.className ?? ""}`}>
      <div className="panel-head">
        <div>
          <h2>{props.titulo}</h2>
          {props.descricao && <p className="muted">{props.descricao}</p>}
        </div>
        {props.acoes}
      </div>
      {props.children}
    </section>
  );
}

export function Badge({ children, tom = "neutro" }: { children: ReactNode; tom?: Tom | "info" }) {
  return <span className={`badge badge-${tom}`}>{children}</span>;
}

export function faseTom(fase: string | null): Tom {
  if (fase === "Gerência") return "critico";
  if (fase === "Cotação 30 dias") return "atencao";
  return "neutro";
}

export function Modal(props: {
  aberto: boolean;
  onFechar: () => void;
  children: ReactNode;
  largura?: number;
  className?: string;
}) {
  useEffect(() => {
    if (!props.aberto) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && props.onFechar();
    document.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [props.aberto, props.onFechar]);
  if (!props.aberto) return null;
  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && props.onFechar()}>
      <div className={`modal ${props.className ?? ""}`} style={{ maxWidth: props.largura ?? 1100 }} role="dialog" aria-modal="true">
        {props.children}
      </div>
    </div>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <div className="empty">{children}</div>;
}

export function Loading() {
  return <div className="empty">Carregando…</div>;
}

export function ErrorBox({ msg }: { msg: string }) {
  return <div className="alert alert-erro">{msg}</div>;
}

/** Campo de moeda com máscara R$ 0,00 (valor numérico no estado). */
export function MoneyInput(props: { value: number; onChange: (v: number) => void; id?: string; disabled?: boolean }) {
  const fmt = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
  return (
    <input
      id={props.id}
      className="input money"
      inputMode="numeric"
      disabled={props.disabled}
      value={fmt.format(props.value || 0)}
      onChange={(e) => {
        const digitos = e.target.value.replace(/\D/g, "");
        props.onChange(Number(digitos || "0") / 100);
      }}
    />
  );
}
