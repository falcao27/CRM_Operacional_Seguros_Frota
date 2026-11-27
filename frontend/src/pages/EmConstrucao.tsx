import { PageHeader } from "../components/ui";

export default function EmConstrucao({ trilha, titulo, descricao }: { trilha: string; titulo: string; descricao: string }) {
  return (
    <div className="page">
      <PageHeader trilha={trilha} titulo={titulo} descricao={descricao} />
      <section className="card panel em-construcao">
        <h2>Painel em construção</h2>
        <p className="muted">Este módulo faz parte da próxima etapa do sistema. O menu e a rota já estão configurados.</p>
      </section>
    </div>
  );
}
