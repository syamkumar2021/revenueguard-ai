"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { motion } from "motion/react";
import Shell from "@/components/Shell";
import FlowTrack from "@/components/FlowTrack";
import { api, getRole } from "@/lib/api";

type Evidence = { id: number; evidence_type: string; source: string; content: string };
type AgentRun = { id: number; agent_name: string; status: string };
type Recovery = { id: number; recommended_amount: string | number; action_type: string; status: string };
type Investigation = {
  id: number;
  variance_id: number;
  status: string;
  root_cause?: string;
  evidence: Evidence[];
  agent_runs: AgentRun[];
  recovery_actions: Recovery[];
};

export default function InvestigationPage() {
  const params = useParams<{ id: string }>();
  const [item, setItem] = useState<Investigation | null>(null);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const canDecide = getRole() === "finance_manager" || getRole() === "admin";

  async function load() {
    const data = await api<Investigation>(`/api/investigations/${params.id}`);
    setItem(data);
  }

  useEffect(() => {
    load().catch(() => setMessage("Investigation not found."));
  }, [params.id]);

  async function decide(path: "approve" | "reject") {
    setBusy(true);
    try {
      const data = await api<Investigation>(`/api/investigations/${params.id}/${path}`, {
        method: "POST",
        body: JSON.stringify({ decided_by: "finance_manager", comments: path }),
      });
      setItem(data);
      setMessage(path === "approve" ? "Approved. Recover when ready." : "Rejected. Recovery will not run.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : `Could not ${path}.`);
    } finally {
      setBusy(false);
    }
  }

  async function recover(recoveryId: number) {
    setBusy(true);
    try {
      const data = await api<{ message: string }>(`/api/recoveries/${recoveryId}/execute`, { method: "POST" });
      setMessage(data.message);
      await load();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not execute recovery.");
    } finally {
      setBusy(false);
    }
  }

  const stage = item?.status === "approved" ? "Recover" : "Approve";

  if (!item) {
    return (
      <Shell>
        <FlowTrack active="" />
        <p>{message || "Loading workspace…"}</p>
      </Shell>
    );
  }

  return (
    <Shell>
      <FlowTrack active={stage} />
      <p className="text-[11px] tracking-[0.28em] text-gold uppercase">Investigation {item.id}</p>
      <h2 className="font-display mt-2 text-4xl text-pine">Workspace</h2>
      <p className="mt-2 text-ink/55">
        Variance {item.variance_id} · {item.status}
      </p>

      <article className="glass mt-6 rounded-3xl p-6">
        <p className="text-xs uppercase text-ink/45">Root cause</p>
        <p className="mt-2 text-sm leading-7">{item.root_cause || "Not recorded yet."}</p>
      </article>

      {canDecide ? (
        <div className="mt-6 flex flex-wrap gap-3">
          <button disabled={busy} onClick={() => decide("approve")} className="btn rounded-full bg-gold px-6 py-3 text-ink">
            Approve
          </button>
          <button disabled={busy} onClick={() => decide("reject")} className="btn rounded-full border border-clay px-6 py-3 text-clay">
            Reject
          </button>
        </div>
      ) : (
        <p className="mt-6 text-sm text-ink/50">Only a finance manager can approve or recover.</p>
      )}

      <h3 className="mt-8 text-sm uppercase tracking-wide text-ink/45">Agent timeline</h3>
      <div className="mt-3 space-y-3">
        {(item.agent_runs || []).map((run) => (
          <motion.article key={run.id} initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="glass rounded-2xl p-4 text-sm">
            <p className="font-medium text-pine">{run.agent_name}</p>
            <p className="text-ink/55">{run.status}</p>
          </motion.article>
        ))}
      </div>

      <h3 className="mt-8 text-sm uppercase tracking-wide text-ink/45">Evidence</h3>
      <div className="mt-3 space-y-3">
        {(item.evidence || []).map((row) => (
          <article key={row.id} className="glass rounded-2xl p-4 text-sm">
            <p className="text-pine">
              {row.evidence_type} · {row.source}
            </p>
            <p className="mt-2 text-ink/70">{row.content}</p>
          </article>
        ))}
      </div>

      <h3 className="mt-8 text-sm uppercase tracking-wide text-ink/45">Recovery</h3>
      <div className="mt-3 space-y-3">
        {(item.recovery_actions || []).map((row) => (
          <article key={row.id} className="glass flex flex-wrap items-center justify-between gap-3 rounded-2xl p-4 text-sm">
            <div>
              <p className="text-pine">{row.action_type}</p>
              <p>
                {Number(row.recommended_amount).toLocaleString()} · {row.status}
              </p>
            </div>
            {canDecide && row.status !== "executed" ? (
              <button disabled={busy} onClick={() => recover(row.id)} className="btn rounded-full bg-pine px-4 py-2 text-paper">
                Recover
              </button>
            ) : null}
          </article>
        ))}
      </div>
      {message ? <p className="mt-4 text-sm text-pine">{message}</p> : null}
    </Shell>
  );
}