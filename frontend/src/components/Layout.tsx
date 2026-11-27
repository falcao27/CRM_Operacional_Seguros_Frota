import { useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import Icon from "./Icon";

const grupos = [
  {
    titulo: "Ramos / Frota",
    itens: [
      { to: "/ramos/frota/dashboard", label: "Dashboard", icon: "dashboard" },
      { to: "/ramos/frota/clientes", label: "Clientes", icon: "clientes" },
      { to: "/ramos/frota/leads", label: "Leads", icon: "leads" },
      { to: "/ramos/frota/agenda", label: "Agenda", icon: "agenda" },
    ],
  },
  {
    titulo: "Operação",
    itens: [
      { to: "/renovacoes", label: "Renovações", icon: "renovacoes" },
      { to: "/acessos", label: "Acessos", icon: "acessos" },
    ],
  },
];

export default function Layout() {
  const [aberto, setAberto] = useState(false);
  const loc = useLocation();
  return (
    <div className="app">
      <aside className={`sidebar ${aberto ? "is-open" : ""}`}>
        <div className="brand">
          <div className="brand-mark">PV</div>
          <div>
            <strong>Prime Valle</strong>
            <span>Corretora de Seguros</span>
          </div>
        </div>
        <nav>
          {grupos.map((g) => (
            <div key={g.titulo} className="nav-group">
              <div className="nav-title">{g.titulo}</div>
              {g.itens.map((i) => (
                <NavLink key={i.to} to={i.to} className="nav-item" onClick={() => setAberto(false)}>
                  <Icon name={i.icon} />
                  {i.label}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
        <div className="sidebar-foot">Acompanhamento Ramos Frota</div>
      </aside>
      {aberto && <div className="sidebar-backdrop" onClick={() => setAberto(false)} />}
      <main className="content" key={loc.pathname}>
        <button className="menu-toggle" onClick={() => setAberto(true)} aria-label="Abrir menu">
          <Icon name="menu" />
        </button>
        <Outlet />
      </main>
    </div>
  );
}
