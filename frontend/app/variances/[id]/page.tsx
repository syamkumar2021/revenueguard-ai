"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Shell from "@/components/Shell";
import FlowTrack from "@/components/FlowTrack";
import { api, getRole } from "@/lib/api";

type Variance = {
  id: number;
  customer_name: string;
  contract_number: string;
  expected_amount: string | number;
  actual_amount: string | number;
  variance_amount: string | number;
  status: string;
  notes?: string;
};

type Investigation = {
  id: number;
  variance_id: number;
  status: string;
  root_cause?: string;
  evidence: { id: number; evidence_type: string; source: string; content: string }[];
  agent_runs: { id: number; agent_name: string; status: string }[];
  recovery_actions: { id: number; recommended_amount: string | number; action_type: string; status: string }[];
};

function money(value: string | number) {
  return Number(value || 0).toLocaleString("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 });
}

const CLOSED = new Set(["approved", "rejected", "recovered", "closed"]);

export default function VarianceDetailPage() {
  const params = useParams<{ id: string }>();
  const [item, setItem] = useState<Variance | null>(null);
  const [investigation, setInvestigation] = useState<Investigation | null>(null);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const canDecide = getRole() === "finance_manager" || getRole() === "admin";

  async function load() {
    const variance = await api<Variance>(`/api/variances/${params.id}`);
    setItem(variance);
    try {
      const existing = await api<Investigation>(`/api/investigations/by-variance/${params.id}`);
      setInvestigation(existing);
    } catch {
      setInvestigation(null);
    }
  }

  useEffect(() => {
    load().catch(() => setMessage("Case not found."));
  }, [params.id]);

  const decided =
    CLOSED.has(item?.status || "") ||
    (investigation?.recovery_actions || []).some((row) => ["approved", "rejected", "executed"].includes(row.status));
  const showApprove = canDecide && investigation && !decided && item?.status === "pending_approval";

  async function decide(path: "approve" | "reject") {
    if (!investigation || !open) return;
    setBusy(true);
    setMessage(path === "approve" ? "Posting billing adjustment…" : "Rejecting…");
    try {
      const data = await api<Investigation>(`/api/investigations/${investigation.id}/${path}`, {
        method: "POST",
        body: JSON.stringify({ decided_by: "finance_manager", comments: path }),
      });
      if (path === "approve") {
        // Backend approve already executes recovery and sends one mail.
        setMessage("Billing adjustment posted. Actual now equals Expected.");
      } else {
        setMessage("Rejected. Billing left unchanged.");
      }
      await load();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : `Could not ${path}.`);
    } finally {
      setBusy(false);
    }
  }

  async function continueCase() {
    if (!item) return;
    setBusy(true);
    setMessage("Running investigation…");
    try {
      await api("/api/investigations/start", {
        method: "POST",
        body: JSON.stringify({ variance_id: item.id }),
      });
      setMessage("Investigation finished. Approve to post the billing adjustment, or reject to leave billing unchanged.");
      await load();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not continue this case.");
    } finally {
      setBusy(false);
    }
  }

  if (!item) {
    return (
      <Shell>
        <FlowTrack active="" />
        <p>{message || "Loading case…"}</p>
      </Shell>
    );
  }

  return (
    <Shell>
      <FlowTrack active={item.status === "recovered" ? "Recover" : decided ? "Approve" : "Detect"} />
      <p className="text-[11px] tracking-[0.28em] text-gold uppercase">Case {item.id}</p>
      <h2 className="font-display mt-2 text-4xl text-pine">{item.customer_name}</h2>
      <p className="mt-2 text-ink/55">
        {item.contract_number} · {item.status}
      </p>
      <div className="mt-8 grid gap-4 md:grid-cols-3">
        <article className="glass rounded-3xl p-6">
          <p className="text-xs uppercase text-ink/45">Expected</p>
          <p className="mt-2 text-2xl">{money(item.expected_amount)}</p>
        </article>
        <article className="glass rounded-3xl p-6">
          <p className="text-xs uppercase text-ink/45">Actual</p>
          <p className="mt-2 text-2xl">{money(item.actual_amount)}</p>
        </article>
        <article className="glass rounded-3xl p-6">
          <p className="text-xs uppercase text-ink/45">Variance</p>
          <p className="mt-2 text-2xl text-clay">{money(item.variance_amount)}</p>
        </article>
      </div>
      <p className="glass mt-6 rounded-3xl p-6 text-sm text-ink/70">{item.notes || "No note."}</p>

      {investigation ? (
        <article className="glass mt-6 rounded-3xl p-6">
          <p className="text-xs uppercase text-gold">Investigation {investigation.id}</p>
          <p className="mt-3 text-sm leading-7">{investigation.root_cause || "No root cause stored."}</p>
          <div className="mt-4 grid gap-2 md:grid-cols-2">
            {(investigation.agent_runs || []).map((run) => (
              <p key={run.id} className="text-sm text-ink/60">
                {run.agent_name} · {run.status}
              </p>
            ))}
          </div>
          <div className="mt-4 space-y-2">
            {(investigation.recovery_actions || []).map((row) => (
              <p key={row.id} className="text-sm">
                {row.action_type} · {money(row.recommended_amount)} · {row.status}
              </p>
            ))}
          </div>
        </article>
      ) : open ? (
        <div className="mt-6">
          <p className="text-sm text-ink/60">This case is still at Detect. Continue it here. You do not need to publish the event again.</p>
          <button type="button" disabled={busy} onClick={continueCase} className="btn mt-4 rounded-full bg-pine px-6 py-3 text-sm text-paper">
            {busy ? "Running…" : "Investigate and send to approval"}
          </button>
        </div>
      ) : (
        <p className="mt-6 text-sm text-ink/50">No investigation on this case yet.</p>
      )}

      {showApprove ? (
        <div className="mt-6 flex flex-wrap gap-3">
          <button type="button" disabled={busy} onClick={() => decide("approve")} className="btn rounded-full bg-gold px-6 py-3 text-ink">
            Approve
          </button>
          <button type="button" disabled={busy} onClick={() => decide("reject")} className="btn rounded-full border border-clay px-6 py-3 text-clay">
            Reject
          </button>
        </div>
            ) : decided ? (
        <p className="mt-6 text-sm text-pine">
          {Number(item.variance_amount) === 0
            ? `No open variance. This ${item.status} case is history. Expected now matches Actual, so publishing the same event will not open a new case.`
            : `This case is already ${item.status}. History only. Approve and Reject are not offered again.`}
        </p>
      ) : null}
      {message ? <p className="mt-3 text-sm text-pine">{message}</p> : null}
    </Shell>
  );
}