import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import DashboardFrota from "./pages/DashboardFrota";
import Clientes from "./pages/Clientes";
import EmConstrucao from "./pages/EmConstrucao";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Navigate to="/ramos/frota/dashboard" replace />} />
        <Route path="/ramos/frota" element={<Navigate to="/ramos/frota/dashboard" replace />} />
        <Route path="/ramos/frota/dashboard" element={<DashboardFrota />} />
        <Route path="/ramos/frota/clientes" element={<Clientes />} />
        <Route path="/ramos/frota/leads" element={<EmConstrucao trilha="Ramos / Frota" titulo="Leads" descricao="Prospecção e funil de novos clientes do ramo Frota." />} />
        <Route path="/ramos/frota/agenda" element={<EmConstrucao trilha="Ramos / Frota" titulo="Agenda" descricao="Compromissos, retornos e follow-ups da equipe." />} />
        <Route path="/renovacoes" element={<EmConstrucao trilha="Operação" titulo="Renovações" descricao="Funil completo de renovações por janela e status." />} />
        <Route path="/acessos" element={<EmConstrucao trilha="Operação" titulo="Acessos" descricao="Usuários, perfis e permissões do sistema." />} />
        <Route path="*" element={<Navigate to="/ramos/frota/dashboard" replace />} />
      </Route>
    </Routes>
  );
}
