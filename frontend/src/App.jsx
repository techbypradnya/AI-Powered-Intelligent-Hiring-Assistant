import { useState } from "react";
import Navbar from "./components/Navbar.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import CandidateDirectory from "./pages/CandidateDirectory.jsx";

export default function App() {
  const [activePage, setActivePage] = useState("dashboard");

  return (
    <div className="min-h-screen bg-ink">
      <Navbar activePage={activePage} onNavigate={setActivePage} />
      {activePage === "dashboard" ? <Dashboard /> : <CandidateDirectory />}
    </div>
  );
}
