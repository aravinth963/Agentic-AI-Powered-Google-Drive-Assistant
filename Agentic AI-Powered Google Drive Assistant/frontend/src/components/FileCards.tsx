import React from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ExternalLink,
  FileCode,
  FileImage,
  FileSpreadsheet,
  FileText,
  Folder,
  GitCompare,
  Sparkles,
} from "lucide-react";
import {
  DriveFile,
  FileComparison,
  PendingConfirmation,
  StructuredSummary,
} from "../types";

export const FileTypeIcon: React.FC<{ mimeType: string; className?: string }> = ({
  mimeType,
  className = "w-4 h-4",
}) => {
  if (mimeType.includes("folder")) {
    return <Folder className={`${className} text-amber-400`} />;
  }
  if (mimeType.includes("pdf")) {
    return <FileText className={`${className} text-rose-400`} />;
  }
  if (mimeType.includes("spreadsheet") || mimeType.includes("excel") || mimeType.includes("csv")) {
    return <FileSpreadsheet className={`${className} text-emerald-400`} />;
  }
  if (mimeType.includes("image")) {
    return <FileImage className={`${className} text-sky-400`} />;
  }
  if (mimeType.includes("document") || mimeType.includes("word")) {
    return <FileText className={`${className} text-blue-400`} />;
  }
  return <FileCode className={`${className} text-violet-400`} />;
};

function formatFileMeta(mimeType: string, bytes: number | null): string {
  if (mimeType.includes("folder")) return "Folder";
  if (mimeType === "application/vnd.google-apps.document") return "Google Doc";
  if (mimeType === "application/vnd.google-apps.spreadsheet") return "Google Sheet";
  if (mimeType === "application/vnd.google-apps.presentation") return "Google Slides";
  if (!bytes) return "Drive File";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export const DriveFileCards: React.FC<{
  files: DriveFile[];
  onQuickPrompt?: (prompt: string) => void;
}> = ({ files, onQuickPrompt }) => {
  if (!files.length) return null;
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5 mt-3">
      {files.slice(0, 24).map((file) => (
        <div
          key={file.id}
          className="bg-[#181A24] border border-[#282B3B] hover:border-[#3D425B] rounded-xl p-3 flex flex-col justify-between gap-2 transition-colors"
        >
          <div className="flex items-start justify-between gap-2">
            <div className="flex items-start gap-2.5 min-w-0">
              <div className="p-2 rounded-lg bg-[#212433] shrink-0">
                <FileTypeIcon mimeType={file.mimeType} />
              </div>
              <div className="min-w-0">
                <p className="text-xs font-medium text-zinc-100 truncate" title={file.name}>
                  {file.name}
                </p>
                <p className="text-[11px] text-zinc-500 mt-0.5">
                  {formatFileMeta(file.mimeType, file.size)} •{" "}
                  {file.modifiedTime
                    ? new Date(file.modifiedTime).toLocaleDateString()
                    : "Drive item"}
                </p>
              </div>
            </div>
            <a
              href={file.webViewLink}
              target="_blank"
              rel="noreferrer"
              className="text-zinc-400 hover:text-white p-1 rounded shrink-0"
              title="Open in Google Drive"
            >
              <ExternalLink className="w-3.5 h-3.5" />
            </a>
          </div>

          {file.snippet && (
            <p className="text-[11px] text-zinc-400 line-clamp-2 bg-[#13151D] rounded-lg px-2 py-1.5 border border-[#222534]">
              &quot;{file.snippet}&quot;
            </p>
          )}

          {onQuickPrompt && (
            <div className="flex items-center gap-2 pt-1">
              {file.mimeType.includes("folder") ? (
                <button
                  onClick={() =>
                    onQuickPrompt(
                      `List all files inside the folder "${file.name}" (folder ID: ${file.id})`
                    )
                  }
                  className="text-[11px] px-2 py-1 rounded-md bg-[#232637] hover:bg-[#6E56CF] text-zinc-200 transition-colors"
                >
                  Open Folder Files
                </button>
              ) : (
                <>
                  <button
                    onClick={() =>
                      onQuickPrompt(
                        `Summarize the document "${file.name}" (file ID: ${file.id})`
                      )
                    }
                    className="text-[11px] px-2 py-1 rounded-md bg-[#232637] hover:bg-[#6E56CF] text-zinc-200 transition-colors"
                  >
                    Summarize
                  </button>
                  <button
                    onClick={() =>
                      onQuickPrompt(
                        `Read "${file.name}" (file ID: ${file.id}) and explain key points`
                      )
                    }
                    className="text-[11px] px-2 py-1 rounded-md bg-[#232637] hover:bg-[#2E3247] text-zinc-300 transition-colors"
                  >
                    Key Points
                  </button>
                </>
              )}
            </div>
          )}
        </div>
      ))}
    </div>
  );
};

export const SummaryCard: React.FC<{ summary: StructuredSummary }> = ({
  summary,
}) => (
  <div className="mt-3 bg-[#171924] border border-[#2C3044] rounded-2xl p-4 space-y-3">
    <div className="flex items-start justify-between gap-3 border-b border-[#262939] pb-3">
      <div className="flex items-center gap-2">
        <Sparkles className="w-4 h-4 text-emerald-400 shrink-0" />
        <h4 className="text-sm font-semibold text-white">{summary.title}</h4>
      </div>
      {summary.web_view_link && (
        <a
          href={summary.web_view_link}
          target="_blank"
          rel="noreferrer"
          className="inline-flex items-center gap-1 text-[11px] px-2.5 py-1 rounded-full bg-[#242737] hover:bg-[#6E56CF] text-zinc-200 transition-colors shrink-0"
        >
          Open in Drive <ExternalLink className="w-3 h-3" />
        </a>
      )}
    </div>

    <div className="space-y-1">
      <p className="text-[11px] uppercase tracking-wider text-zinc-400 font-semibold">
        Short Overview
      </p>
      <p className="text-xs text-zinc-200 leading-relaxed">{summary.overview}</p>
    </div>

    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
      {summary.main_points?.length > 0 && (
        <div className="bg-[#12141C] rounded-xl p-3 border border-[#232636]">
          <p className="text-[11px] uppercase tracking-wider text-sky-400 font-semibold mb-1.5">
            Main Points
          </p>
          <ul className="space-y-1 text-xs text-zinc-300 list-disc pl-4">
            {summary.main_points.map((pt, i) => (
              <li key={i}>{pt}</li>
            ))}
          </ul>
        </div>
      )}

      {summary.important_information?.length > 0 && (
        <div className="bg-[#12141C] rounded-xl p-3 border border-[#232636]">
          <p className="text-[11px] uppercase tracking-wider text-violet-400 font-semibold mb-1.5">
            Important Information
          </p>
          <ul className="space-y-1 text-xs text-zinc-300 list-disc pl-4">
            {summary.important_information.map((pt, i) => (
              <li key={i}>{pt}</li>
            ))}
          </ul>
        </div>
      )}

      {summary.key_findings?.length > 0 && (
        <div className="bg-[#12141C] rounded-xl p-3 border border-[#232636]">
          <p className="text-[11px] uppercase tracking-wider text-emerald-400 font-semibold mb-1.5">
            Key Findings
          </p>
          <ul className="space-y-1 text-xs text-zinc-300 list-disc pl-4">
            {summary.key_findings.map((pt, i) => (
              <li key={i}>{pt}</li>
            ))}
          </ul>
        </div>
      )}

      {summary.action_items?.length > 0 && (
        <div className="bg-[#12141C] rounded-xl p-3 border border-[#232636]">
          <p className="text-[11px] uppercase tracking-wider text-amber-400 font-semibold mb-1.5">
            Action Items
          </p>
          <ul className="space-y-1 text-xs text-zinc-300 list-disc pl-4">
            {summary.action_items.map((pt, i) => (
              <li key={i}>{pt}</li>
            ))}
          </ul>
        </div>
      )}
    </div>

    {summary.conclusion && (
      <div className="bg-[#13151F] rounded-xl p-3 border border-[#252839]">
        <p className="text-[11px] uppercase tracking-wider text-zinc-400 font-semibold mb-1">
          Conclusion
        </p>
        <p className="text-xs text-zinc-200 leading-relaxed">
          {summary.conclusion}
        </p>
      </div>
    )}
  </div>
);

export const ComparisonCard: React.FC<{ comparison: FileComparison }> = ({
  comparison,
}) => (
  <div className="mt-3 bg-[#171924] border border-[#2C3044] rounded-2xl p-4 space-y-3">
    <div className="flex items-center justify-between flex-wrap gap-2 border-b border-[#262939] pb-2.5">
      <div className="flex items-center gap-2 text-xs font-semibold text-white">
        <GitCompare className="w-4 h-4 text-violet-400" />
        <span>{comparison.file_1.name}</span>
        <span className="text-zinc-500">vs</span>
        <span>{comparison.file_2.name}</span>
      </div>
    </div>

    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
      <div className="bg-[#12141C] rounded-xl p-3 border border-[#232636]">
        <p className="text-[11px] uppercase tracking-wider text-emerald-400 font-semibold mb-1.5">
          Similarities
        </p>
        <ul className="space-y-1 text-xs text-zinc-300 list-disc pl-4">
          {comparison.similarities.map((item, i) => (
            <li key={i}>{item}</li>
          ))}
        </ul>
      </div>
      <div className="bg-[#12141C] rounded-xl p-3 border border-[#232636]">
        <p className="text-[11px] uppercase tracking-wider text-amber-400 font-semibold mb-1.5">
          Differences
        </p>
        <ul className="space-y-1 text-xs text-zinc-300 list-disc pl-4">
          {comparison.differences.map((item, i) => (
            <li key={i}>{item}</li>
          ))}
        </ul>
      </div>
    </div>

    {comparison.key_takeaway && (
      <p className="text-xs text-zinc-200 bg-[#13151F] rounded-xl p-3 border border-[#252839]">
        <span className="font-semibold text-white">Takeaway: </span>
        {comparison.key_takeaway}
      </p>
    )}
  </div>
);

export const ConfirmationBanner: React.FC<{
  confirmation: PendingConfirmation;
  onConfirm: (id: string, approve: boolean) => void;
  disabled?: boolean;
}> = ({ confirmation, onConfirm, disabled }) => (
  <div className="mt-3 bg-amber-500/10 border border-amber-500/30 rounded-xl p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
    <div className="flex items-start gap-2.5">
      <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
      <div>
        <p className="text-xs font-semibold text-amber-200">
          Confirmation Required
        </p>
        <p className="text-xs text-zinc-300 mt-0.5">
          {confirmation.description}
        </p>
      </div>
    </div>
    <div className="flex items-center gap-2 shrink-0">
      <button
        disabled={disabled}
        onClick={() => onConfirm(confirmation.confirmation_id, false)}
        className="px-3 py-1.5 rounded-lg bg-[#232635] hover:bg-[#2F3347] text-xs text-zinc-200 disabled:opacity-50"
      >
        Cancel
      </button>
      <button
        disabled={disabled}
        onClick={() => onConfirm(confirmation.confirmation_id, true)}
        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-amber-500 hover:bg-amber-400 text-xs font-semibold text-black disabled:opacity-50"
      >
        <CheckCircle2 className="w-3.5 h-3.5" />
        Confirm
      </button>
    </div>
  </div>
);
