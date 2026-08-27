import { Radar } from "lucide-react";

export default function Navbar({ activePage, onNavigate }) {
  const tabs = [
    { id: "dashboard", label: "Screening console" },
    { id: "candidates", label: "Candidates" },
  ];

  return (
    <header className="border-b border-line px-8 py-4">
      <div className="flex flex-col gap-4 xl:flex-row xl:items-center xl:justify-between">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-md bg-signal/10 text-signal">
            <Radar size={18} strokeWidth={2.2} />
          </div>
          <div>
            <h1 className="font-display text-[15px] font-semibold leading-none tracking-tight text-white">
              Hire Signal
            </h1>
            <p className="text-[11px] leading-none text-ink2 mt-1">AI-Powered Intelligent Hiring Assistant</p>
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => onNavigate(tab.id)}
              className={`rounded-full border px-4 py-2 text-[12px] font-medium transition ${
                activePage === tab.id
                  ? "border-signal bg-signal/10 text-white"
                  : "border-line bg-surface text-ink2 hover:border-signal hover:text-white"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>
    </header>
  );
}
