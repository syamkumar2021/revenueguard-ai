"use client";

import { FormEvent, useRef, useState } from "react";
import Shell from "@/components/Shell";
import FlowTrack from "@/components/FlowTrack";
import { api } from "@/lib/api";

export default function AskPage() {
  const [question, setQuestion] = useState("What price escalation applies to Acme from July 2026?");
  const [contractId, setContractId] = useState("1");
  const [files, setFiles] = useState<File[]>([]);
  const [answer, setAnswer] = useState("");
  const [note, setNote] = useState("");
  const [attaching, setAttaching] = useState(false);
  const [asking, setAsking] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);

  function openPicker() {
    fileInput.current?.click();
  }

    async function attachFiles() {
    if (files.length === 0) {
      openPicker();
      setNote("Choose one or more files.");
      return;
    }
    const body = new FormData();
    body.append("contract_id", contractId);
    files.forEach((file) => body.append("files", file));
    setAttaching(true);
    try {
      await api("/api/rag/ingest", { method: "POST", body });
      setNote(`${files.length} file(s) attached to contract ${contractId}. Same filename replaces the previous copy.`);
      setFiles([]);
    } catch (error) {
      setNote(error instanceof Error ? error.message : "Attach failed.");
    } finally {
      setAttaching(false);
    }
  }

    async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setAsking(true);
    try {
      const data = await api<{ answer: string }>("/api/rag/query", {
        method: "POST",
        body: JSON.stringify({ question, contract_id: Number(contractId) || null }),
      });
      setAnswer(data.answer);
    } catch (error) {
      setNote(error instanceof Error ? error.message : "Query failed.");
    } finally {
      setAsking(false);
    }
  }

    return (
    <Shell>
      <FlowTrack active="" />
      <p className="text-[11px] tracking-[0.28em] text-gold uppercase">Contract desk</p>
      <h2 className="font-display mt-2 text-4xl text-pine">Ask the corpus</h2>

      <div className="glass mt-8 rounded-3xl p-6">
        <label className="text-xs uppercase tracking-wide text-ink/45">Contract id</label>
        <input
          className="mt-2 w-32 rounded-2xl border border-white/70 bg-white/60 px-3 py-2 outline-none"
          value={contractId}
          onChange={(e) => setContractId(e.target.value)}
        />
        <input
          ref={fileInput}
          className="hidden"
          type="file"
          multiple
          accept=".txt,.md,.pdf,.docx,.xlsx,.xls,.csv,.json"
          onChange={(e) => setFiles(Array.from(e.target.files || []))}
        />
        <button type="button" disabled={attaching} onClick={openPicker} className="btn mt-4 rounded-full border border-pine px-5 py-2 text-sm text-pine">
          Choose files
        </button>
        <p className="mt-3 text-sm text-ink/60">
          {files.length ? files.map((file) => file.name).join(", ") : "No files chosen."}
        </p>
        <button type="button" disabled={attaching || files.length === 0} onClick={attachFiles} className="btn mt-4 rounded-full bg-pine px-5 py-2 text-sm text-paper">
          {attaching ? "Attaching…" : "Attach"}
        </button>
      </div>

      <form onSubmit={onSubmit} className="glass mt-6 rounded-3xl p-6">
        <textarea
          className="min-h-28 w-full rounded-2xl border border-white/70 bg-white/60 p-4 outline-none"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
        />
        <button disabled={asking} className="btn mt-4 rounded-full bg-pine px-6 py-3 text-paper">
          {asking ? "Working…" : "Ask"}
        </button>
      </form>
      {note ? <p className="mt-4 text-sm text-pine">{note}</p> : null}
      {answer ? <article className="glass mt-6 rounded-3xl p-6 leading-7">{answer}</article> : null}
    </Shell>
  );
}