import { useRef, useState } from "react";
import { UploadCloud, FileText } from "lucide-react";

export default function UploadResumes({ onUpload, resumeCount, uploading }) {
  const inputRef = useRef(null);
  const [dragOver, setDragOver] = useState(false);

  const handleFiles = (fileList) => {
    if (fileList && fileList.length) onUpload(fileList);
  };

  return (
    <div className="rounded-xl border border-line bg-surface">
      <div className="flex items-center justify-between border-b border-line px-5 py-3.5">
        <div className="flex items-center gap-2">
          <FileText size={15} className="text-ink2" />
          <span className="font-display text-[13px] font-semibold text-white">Candidate resumes</span>
        </div>
        <span className="font-mono text-[11px] text-ink2">{resumeCount} loaded</span>
      </div>

      <div className="p-5">
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragOver(false);
            handleFiles(e.dataTransfer.files);
          }}
          onClick={() => inputRef.current?.click()}
          className={`flex cursor-pointer flex-col items-center justify-center gap-2 rounded-lg border border-dashed py-8 text-center transition-colors ${
            dragOver ? "border-signal bg-signal/5" : "border-line hover:border-signal/40"
          }`}
        >
          <UploadCloud size={22} className={dragOver ? "text-signal" : "text-ink2"} />
          <p className="text-[13px] text-white">
            {uploading ? "Parsing resumes…" : "Drop resumes here, or click to browse"}
          </p>
          <p className="text-[11px] text-ink2">PDF, DOCX, or TXT — multiple files supported</p>
          <input
            ref={inputRef}
            type="file"
            multiple
            accept=".pdf,.docx,.txt,.md"
            className="hidden"
            onChange={(e) => handleFiles(e.target.files)}
          />
        </div>
      </div>
    </div>
  );
}
