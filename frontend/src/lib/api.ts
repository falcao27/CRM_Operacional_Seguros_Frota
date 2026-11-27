import type {
  Apolice, ApoliceInput, Cliente, ClienteInput, ClienteListResponse, Contato, ContatoInput,
  ConsultaCnpj, Corretora, DashboardFrota, Endosso, EndossoInput, ResultadoImportacao, Seguradora,
} from "./types";

const BASE = (import.meta.env.VITE_API_URL as string | undefined) ?? "";

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

async function req<T>(path: string, init: RequestInit = {}): Promise<T> {
  const isForm = init.body instanceof FormData;
  const res = await fetch(BASE + path, {
    ...init,
    headers: isForm ? init.headers : { "Content-Type": "application/json", ...(init.headers ?? {}) },
  });
  if (!res.ok) {
    let msg = `Erro ${res.status}`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") msg = body.detail;
      else if (Array.isArray(body.detail)) msg = body.detail.map((d: { msg: string }) => d.msg).join("; ");
    } catch { /* corpo não-JSON */ }
    throw new ApiError(res.status, msg);
  }
  return (res.status === 204 ? undefined : await res.json()) as T;
}

const json = (method: string, body: unknown): RequestInit => ({ method, body: JSON.stringify(body) });

export interface FiltrosClientes {
  busca?: string;
  seguradora_id?: string;
  ramo?: string;
  corretora_id?: string;
  incluir_inativos?: boolean;
  ordem?: string;
  direcao?: "asc" | "desc";
  pagina?: number;
  por_pagina?: number;
}

export const api = {
  dashboardFrota: () => req<DashboardFrota>("/api/dashboard/frota"),

  seguradoras: () => req<Seguradora[]>("/api/seguradoras"),
  corretoras: () => req<Corretora[]>("/api/corretoras"),
  ramos: () => req<string[]>("/api/ramos"),
  consultarCnpj: (cnpj: string) => req<ConsultaCnpj>(`/api/cnpj/${cnpj.replace(/\D/g, "")}`),

  clientes: (f: FiltrosClientes) => {
    const q = new URLSearchParams();
    Object.entries(f).forEach(([k, v]) => { if (v !== undefined && v !== "" && v !== false) q.set(k, String(v)); });
    return req<ClienteListResponse>(`/api/clientes?${q}`);
  },
  cliente: (id: number) => req<Cliente>(`/api/clientes/${id}`),
  criarCliente: (d: ClienteInput) => req<Cliente>("/api/clientes", json("POST", d)),
  atualizarCliente: (id: number, d: ClienteInput) => req<Cliente>(`/api/clientes/${id}`, json("PUT", d)),

  contatos: (clienteId: number) => req<Contato[]>(`/api/clientes/${clienteId}/contatos`),
  criarContato: (clienteId: number, d: ContatoInput) => req<Contato>(`/api/clientes/${clienteId}/contatos`, json("POST", d)),
  atualizarContato: (id: number, d: ContatoInput) => req<Contato>(`/api/contatos/${id}`, json("PUT", d)),
  excluirContato: (id: number) => req<void>(`/api/contatos/${id}`, { method: "DELETE" }),

  apolices: (clienteId: number) => req<Apolice[]>(`/api/clientes/${clienteId}/apolices`),
  criarApolice: (clienteId: number, d: ApoliceInput) => req<Apolice>(`/api/clientes/${clienteId}/apolices`, json("POST", d)),
  atualizarApolice: (id: number, d: ApoliceInput) => req<Apolice>(`/api/apolices/${id}`, json("PUT", d)),
  excluirApolice: (id: number) => req<void>(`/api/apolices/${id}`, { method: "DELETE" }),

  endossos: (apoliceId: number) => req<Endosso[]>(`/api/apolices/${apoliceId}/endossos`),
  criarEndosso: (apoliceId: number, d: EndossoInput) => req<Endosso>(`/api/apolices/${apoliceId}/endossos`, json("POST", d)),
  atualizarEndosso: (id: number, d: EndossoInput) => req<Endosso>(`/api/endossos/${id}`, json("PUT", d)),
  excluirEndosso: (id: number) => req<void>(`/api/endossos/${id}`, { method: "DELETE" }),

  registrarMovimentacao: (apoliceId: number, descricao: string) =>
    req(`/api/apolices/${apoliceId}/movimentacoes`, json("POST", { tipo: "Contato", descricao })),

  importarPlanilha: (arquivo: File) => {
    const fd = new FormData();
    fd.append("arquivo", arquivo);
    fd.append("ramo", "Frota");
    return req<ResultadoImportacao>("/api/importacao/clientes", { method: "POST", body: fd });
  },
  urlModeloPlanilha: `${BASE}/api/importacao/modelo`,
};
