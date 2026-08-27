import { useState } from "react";
import { Briefcase, Plus, X } from "lucide-react";

export default function JobPanel({ jobs, activeJob, onSelectJob, onCreateJob }) {
  const [showForm, setShowForm] = useState(jobs.length === 0);
  const [title, setTitle] = useState("");
  const [company, setCompany] = useState("");
  const [description, setDescription] = useState("");
  const [skillsInput, setSkillsInput] = useState("");
  const [minExp, setMinExp] = useState(0);

  const submit = async (e) => {
    e.preventDefault();
    if (!title.trim() || !description.trim()) return;
    const required_skills = skillsInput
      .split(",")
      .map((s) => s.trim().toLowerCase())
      .filter(Boolean);
    await onCreateJob({ title, company, description, required_skills, min_experience_years: Number(minExp) || 0 });
    setTitle("");
    setCompany("");
    setDescription("");
    setSkillsInput("");
    setMinExp(0);
    setShowForm(false);
  };

  return (
    <div className="rounded-xl border border-line bg-surface">
      <div className="flex items-center justify-between border-b border-line px-5 py-3.5">
        <div className="flex items-center gap-2">
          <Briefcase size={15} className="text-ink2" />
          <span className="font-display text-[13px] font-semibold text-white">Job description</span>
        </div>
        <button
          onClick={() => setShowForm((v) => !v)}
          className="flex items-center gap-1 rounded-md border border-line px-2.5 py-1 text-[11px] text-ink2 hover:border-signal/50 hover:text-signal transition-colors"
        >
          {showForm ? <X size={12} /> : <Plus size={12} />}
          {showForm ? "cancel" : "new role"}
        </button>
      </div>

      {showForm ? (
        <form onSubmit={submit} className="space-y-3 p-5">
          <div className="grid grid-cols-2 gap-3">
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Role title"
              className="rounded-lg border border-line bg-ink px-3 py-2 text-sm text-white placeholder:text-ink2/60 outline-none focus:border-signal"
              required
            />
            <input
              value={company}
              onChange={(e) => setCompany(e.target.value)}
              placeholder="Company (optional)"
              className="rounded-lg border border-line bg-ink px-3 py-2 text-sm text-white placeholder:text-ink2/60 outline-none focus:border-signal"
            />
          </div>
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Paste the full job description..."
            rows={4}
            className="w-full resize-none rounded-lg border border-line bg-ink px-3 py-2 text-sm text-white placeholder:text-ink2/60 outline-none focus:border-signal"
            required
          />
          <div className="grid grid-cols-[1fr_auto] gap-3">
            <input
              value={skillsInput}
              onChange={(e) => setSkillsInput(e.target.value)}
              placeholder="Required skills, comma separated (python, sql, aws...)"
              className="rounded-lg border border-line bg-ink px-3 py-2 text-sm text-white placeholder:text-ink2/60 outline-none focus:border-signal"
            />
            <input
              value={minExp}
              onChange={(e) => setMinExp(e.target.value)}
              type="number"
              min="0"
              step="0.5"
              placeholder="Min yrs"
              className="w-24 rounded-lg border border-line bg-ink px-3 py-2 text-sm text-white placeholder:text-ink2/60 outline-none focus:border-signal"
            />
          </div>
          <button
            type="submit"
            className="w-full rounded-lg bg-signal py-2 text-sm font-medium text-ink hover:bg-signal/90 transition-colors"
          >
            Save role
          </button>
        </form>
      ) : (
        <div className="p-3">
          {jobs.length === 0 && <p className="px-2 py-3 text-[13px] text-ink2">No roles yet — add one to get started.</p>}
          <div className="space-y-1.5">
            {jobs.map((job) => (
              <button
                key={job.id}
                onClick={() => onSelectJob(job)}
                className={`w-full rounded-lg border px-3 py-2.5 text-left transition-colors ${
                  activeJob?.id === job.id
                    ? "border-signal/50 bg-signal/5"
                    : "border-transparent hover:border-line hover:bg-surface-2"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-[13px] font-medium text-white">{job.title}</span>
                  {activeJob?.id === job.id && <span className="h-1.5 w-1.5 rounded-full bg-signal" />}
                </div>
                {job.company && <p className="text-[11px] text-ink2">{job.company}</p>}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
