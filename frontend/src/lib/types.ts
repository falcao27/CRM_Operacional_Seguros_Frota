export interface Seguradora { id: number; nome: string; ativo: boolean }
export interface Corretora { id: number; nome: string; ativo: boolean }

export interface Cliente {
  id: number;
  nome: string;
  fantasia: string | null;
  cpf_cnpj: string | null;
  ie: string | null;
  cnae: string | null;
  descricao_cnae: string | null;
  logradouro: string | null;
  numero: string | null;
  complemento: string | null;
  bairro: string | null;
  cidade: string | null;
  uf: string | null;
  cep: string | null;
  email: string | null;
  setores: string | null;
  observacoes: string | null;
  ativo: boolean;
}
export type ClienteInput = Omit<Cliente, "id">;

export interface ClienteListItem {
  id: number;
  nome: string;
  fantasia: string | null;
  cpf_cnpj: string | null;
  ramos: string[];
  contato_faturamento: { nome: string | null; telefone: string | null };
  total_apolices: number;
  proximo_vencimento: string | null;
  ativo: boolean;
}
export interface ClientesKpis { clientes: number; apolices: number; endossos: number; vencimentos_proximos: number }
export interface ClienteListResponse { items: ClienteListItem[]; total: number; kpis: ClientesKpis }

export interface Telefone { id?: number; numero: string; tipo: string; principal: boolean }
export interface Contato {
  id: number;
  cliente_id: number;
  nome: string;
  cargo: string | null;
  tipo: string;
  email: string | null;
  principal: boolean;
  observacoes: string | null;
  telefones: Telefone[];
}
export type ContatoInput = Omit<Contato, "id" | "cliente_id">;

export interface ApoliceCorretora {
  id?: number;
  corretora_id: number;
  corretora_nome?: string | null;
  comissao_percentual: number;
  comissao_valor: number;
  principal: boolean;
}
export interface Apolice {
  id: number;
  cliente_id: number;
  seguradora_id: number;
  seguradora_nome: string;
  ramo: string;
  numero: string;
  inicio_vigencia: string | null;
  fim_vigencia: string | null;
  qtde_itens: number;
  itens_atuais: number;
  premio_total: number;
  premio_liquido: number;
  observacoes: string | null;
  cancelada: boolean;
  status: string;
  data_60: string | null;
  status_60: string | null;
  data_30: string | null;
  status_30: string | null;
  status_renovacao: string | null;
  total_endossos: number;
  corretoras: ApoliceCorretora[];
}
export interface ApoliceInput {
  seguradora_id: number;
  ramo: string;
  numero: string;
  inicio_vigencia: string;
  fim_vigencia: string;
  qtde_itens: number;
  premio_total: number;
  premio_liquido: number;
  observacoes: string | null;
  cancelada: boolean;
  status_renovacao: string | null;
  corretoras: ApoliceCorretora[];
}

export interface Endosso {
  id: number;
  apolice_id: number;
  numero: string | null;
  data: string;
  itens_incluidos: number;
  itens_excluidos: number;
  premio: number;
  descricao: string | null;
}
export type EndossoInput = Omit<Endosso, "id" | "apolice_id">;

export interface RenovacaoItem {
  apolice_id: number;
  cliente_id: number;
  cliente: string;
  apolice: string;
  seguradora: string;
  vencimento: string | null;
  dias: number;
  fase: string | null;
  status_renovacao: string | null;
  trabalhada_hoje: boolean;
}
export interface ParcelaItem {
  id: number;
  cliente_id: number;
  cliente: string;
  seguradora: string;
  apolice: string;
  parcela: number;
  vencimento: string;
  valor: number;
  dias: number;
}
export type Tom = "ok" | "atencao" | "critico" | "neutro";
export interface DashboardFrota {
  gerado_em: string;
  kpis: {
    renovacoes_mes: number;
    janela_60: number;
    janela_30: number;
    gerencia: number;
    execucao_pct: number;
    trabalhadas: number;
    carteira_ativa: number;
    pendentes_hoje: number;
    status_manha: { label: string; tom: Tom; detalhe: string };
    seguradoras: number;
  };
  proximas_renovacoes: RenovacaoItem[];
  pendencias: RenovacaoItem[];
  ranking: { posicao: number; seguradora: string; media: number; respostas: number }[];
  recusas: { seguradora: string; recusas: number; cotacoes: number; taxa: number; principal_motivo: string | null }[];
  parcelas: {
    pendentes: { quantidade: number; valor: number };
    em_dia: { quantidade: number; valor: number };
    a_vencer: { quantidade: number; valor: number };
    lista_pendentes: ParcelaItem[];
    lista_a_vencer: ParcelaItem[];
    adimplencia: number;
  };
  leitura_executiva: { tom: Tom; titulo: string; texto: string }[];
}

export interface ResultadoImportacao {
  linhas_lidas: number;
  clientes_criados: number;
  clientes_atualizados: number;
  apolices_criadas: number;
  apolices_atualizadas: number;
  seguradoras_criadas: number;
  corretoras_criadas: number;
  ignoradas: number;
  erros: { linha: number; mensagem: string }[];
}

export interface ConsultaCnpj {
  dados: Pick<ClienteInput, "nome" | "fantasia" | "cpf_cnpj" | "ie" | "cnae" | "descricao_cnae" | "logradouro" | "numero" | "complemento" | "bairro" | "cidade" | "uf" | "cep" | "email">;
  situacao: string | null;
  data_abertura: string | null;
  telefone: string | null;
  qsa: string | null;
  fontes: string[];
}
