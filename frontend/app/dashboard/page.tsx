"use client";

import { FormEvent, useEffect, useState } from "react";
import { motion } from "motion/react";
import Shell from "@/components/Shell";
import FlowTrack from "@/components/FlowTrack";
import { api, getRole } from "@/lib/api";
import Toast from "@/components/ui/Toast";
import Money from "@/components/ui/Money";

type Summary = {
  customer_count: number;
  contract_count: number;
  variance_count: number;
  revenue_at_risk: string | number;
  recoverable: string | number;
  recovered: string | number;
};

type CaseRow = {
  id: number;
  customer_name: string;
  contract_number: string;
  expected_amount: string | number;
  actual_amount: string | number;
  variance_amount: string | number;
  severity: string;
  status: string;
  notes?: string;
};

type Investigation = {
  id: number;
  variance_id: number;
  status: string;
  started_at?: string;
  completed_at?: string;
  root_cause?: string;
  evidence: { id: number; evidence_type: string; source: string; content: string }[];
  agent_runs: { id: number; agent_name: string; status: string }[];
  recovery_actions: { id: number; recommended_amount: string | number; action_type: string; status: string }[];
};

function ist(value?: string) {
  if (!value) return "";
  return new Date(value).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" });
}

function money(value: string | number) {
  return Number(value || 0).toLocaleString("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 });
}

export default function DashboardPage() {
  const [data, setData] = useState<Summary | null>(null);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [decisionBusy, setDecisionBusy] = useState(false);
  const [contractId, setContractId] = useState("1");
  const [source, setSource] = useState("billing");
  const [eventType, setEventType] = useState("invoice.updated");
  const [stage, setStage] = useState("");
  const [eventMeta, setEventMeta] = useState<{ eventType: string; source: string; contractId: string } | null>(null);
  const [caseRow, setCaseRow] = useState<CaseRow | null>(null);
  const [investigation, setInvestigation] = useState<Investigation | null>(null);
  const [decided, setDecided] = useState(false);
  const canDecide = getRole() === "finance_manager" || getRole() === "admin";

  async function loadSummary() {
    const summary = await api<Summary>("/api/dashboard/summary");
    setData(summary);
  }

  useEffect(() => {
    loadSummary().catch(() => setError("Could not load tower. Sign in again if the session expired."));
  }, []);

  async function resetLedger() {
    setBusy(true);
    setNote("");
    setDecided(false);
    setCaseRow(null);
    setInvestigation(null);
    setEventMeta(null);
    setStage("");
    try {
      await api("/api/ingest/reset", { method: "POST" });
      await loadSummary();
      setNote("Ledger reset. Demo contracts reloaded. Publish an event to test again.");
    } catch (e) {
      setNote(e instanceof Error ? e.message : "Reset failed.");
    } finally {
      setBusy(false);
    }
  }

    async function simulateEvent(event: FormEvent) {
    event.preventDefault();
    setNote("");
    setDecided(false);
    setCaseRow(null);
    setInvestigation(null);
    setStage("Event");
    setEventMeta({ eventType, source, contractId });
    setBusy(true);
    try {
      await api("/api/reconciliation/simulate-event", {
        method: "POST",
        body: JSON.stringify({ event_type: eventType, contract_id: Number(contractId), source }),
      });
      const recon = await api<{
        status: string;
        variance_id?: number;
        variance_amount?: string;
        contract_number?: string;
        reason?: string;
      }>(`/api/reconciliation/contracts/${contractId}`, { method: "POST" });
      await loadSummary();
      const amount = Number(recon.variance_amount || 0);
      if (recon.status === "ok" || amount === 0 || recon.reason === "already_adjusted") {
        setStage("Detect");
        setCaseRow({
          id: recon.variance_id || 0,
          customer_name: recon.contract_number || `Contract ${contractId}`,
          contract_number: recon.contract_number || "",
          expected_amount: 0,
          actual_amount: 0,
          variance_amount: 0,
          severity: "low",
          status: "closed",
          notes: "No variance detected. Expected equals Actual, so no new case is opened.",
        });
        setNote("No variance detected. This event did not open a case. The earlier recovered case remains history.");
        return;
      }
      if (!recon.variance_id) {
        setStage("Detect");
        setNote("Event consumed. No variance detected for this contract, so no case was opened.");
        return;
      }
      const detail = await api<CaseRow>(`/api/variances/${recon.variance_id}`);
      setCaseRow(detail);
      setStage("Detect");
      if (["recovered", "approved", "rejected", "closed"].includes(detail.status)) {
        setNote(`${detail.customer_name} is already ${detail.status}. No variance detected, so this event did not open a new case.`);
        return;
      }
      const started = await api<Investigation>("/api/investigations/start", {
        method: "POST",
        body: JSON.stringify({ variance_id: detail.id }),
      });
      setInvestigation(started);
      setStage("Approve");
      setNote(`Variance on ${detail.customer_name}. Waiting for human approval.`);
    } catch (e) {
      setNote(e instanceof Error ? e.message : "Could not run the event flow.");
    } finally {
      setBusy(false);
    }
  }

  async function decide(path: "approve" | "reject") {
    if (!investigation || decisionBusy) return;
    if (decided) {
      setNote("This case is already decided.");
      return;
    }
    setDecisionBusy(true);
    setNote(path === "approve" ? "Sending approval…" : "Sending rejection…");
    try {
      const data = await api<Investigation>(`/api/investigations/${investigation.id}/${path}`, {
        method: "POST",
        body: JSON.stringify({ decided_by: "finance_manager", comments: path }),
      });
      setDecided(true);
      if (path === "approve") {
        // Backend approve already executes recovery and sends ONE recovery mail.
        // Do NOT call /api/recoveries/.../execute here.
        const fresh = await api<Investigation>(`/api/investigations/${investigation.id}`);
        setInvestigation(fresh);
        setStage("Recover");
        setNote("Billing adjustment posted. Adjustment invoice issued. Actual now equals Expected.");
      } else {
        setInvestigation(data);
        setStage("");
        setNote("Rejected. Billing left unchanged. No adjustment invoice.");
      }
      await loadSummary();
    } catch (e) {
      const message = e instanceof Error ? e.message : `Could not ${path}.`;
      setNote(message === "Failed to fetch" ? "API did not answer. Backend is down or still restarting." : message);
    } finally {
      setDecisionBusy(false);
    }
  }

  async function recover(recoveryId: number) {
    setDecisionBusy(true);
    setNote("Posting billing adjustment…");
    try {
      const data = await api<{ message: string }>(`/api/recoveries/${recoveryId}/execute`, { method: "POST" });
      if (investigation) {
        const fresh = await api<Investigation>(`/api/investigations/${investigation.id}`);
        setInvestigation(fresh);
      }
      setStage("");
      setNote(data.message);
      await loadSummary();
    } catch (e) {
      setNote(e instanceof Error ? e.message : "Recovery failed.");
    } finally {
      setDecisionBusy(false);
    }
  }

  const cards = data
    ? [
        { label: "Customers", value: String(data.customer_count) },
        { label: "Contracts", value: String(data.contract_count) },
        { label: "Open cases", value: String(data.variance_count) },
        { label: "At risk", value: money(data.revenue_at_risk) },
        { label: "Recoverable", value: money(data.recoverable) },
        { label: "Recovered", value: money(data.recovered) },
      ]
    : [];

  return (
    <Shell>
      <FlowTrack active={stage} />
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-[11px] tracking-[0.28em] text-gold uppercase">Control tower</p>
          <h2 className="font-display mt-2 text-4xl text-pine">Autonomous case rail</h2>
        </div>
        <button type="button" onClick={resetLedger} disabled={busy} className="btn rounded-full border border-pine px-5 py-2 text-sm text-pine">
          Reset ledger
        </button>
      </div>
      <Toast message={error || note} tone={error ? "warn" : "ok"} />

            <div className="mt-8 grid gap-4 md:grid-cols-3">
        {!data && !error
          ? [1, 2, 3, 4, 5, 6].map((item) => (
              <div key={item} className="glass h-28 rounded-3xl p-6">
                <div className="skeleton h-3 w-20 rounded-full" />
                <div className="skeleton mt-5 h-8 w-28 rounded-full" />
              </div>
            ))
          : cards.map((card, index) => (
              <motion.article key={card.label} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: index * 0.03 }} className="panel flex h-28 flex-col items-center justify-center rounded-3xl p-6 text-center">
                <p className="text-xs tracking-wide text-ink/55 uppercase">{card.label}</p>
                <p className="font-display money mt-3 text-3xl text-pine">{card.value}</p>
              </motion.article>
            ))}
      </div>

      <form onSubmit={simulateEvent} className="glass mt-8 rounded-3xl p-6">
        <p className="text-[11px] tracking-[0.22em] text-gold uppercase">Start here</p>
        <h3 className="font-display mt-2 text-2xl text-pine">Simulate source event</h3>
        <div className="mt-6 grid gap-4 md:grid-cols-3">
          <label className="block text-xs uppercase tracking-wide text-ink/45">
            Event type
            <select className="mt-2 w-full rounded-2xl border border-white/70 bg-white/60 px-3 py-3 text-sm outline-none" value={eventType} onChange={(e) => setEventType(e.target.value)}>
              <option value="invoice.created">invoice.created</option>
              <option value="invoice.updated">invoice.updated</option>
              <option value="usage.posted">usage.posted</option>
              <option value="contract.amended">contract.amended</option>
            </select>
          </label>
          <label className="block text-xs uppercase tracking-wide text-ink/45">
            Contract id
            <input className="mt-2 w-full rounded-2xl border border-white/70 bg-white/60 px-3 py-3 text-sm outline-none" value={contractId} onChange={(e) => setContractId(e.target.value)} />
          </label>
          <label className="block text-xs uppercase tracking-wide text-ink/45">
            Source
            <select className="mt-2 w-full rounded-2xl border border-white/70 bg-white/60 px-3 py-3 text-sm outline-none" value={source} onChange={(e) => setSource(e.target.value)}>
              <option value="billing">billing</option>
              <option value="usage">usage</option>
              <option value="contract">contract</option>
            </select>
          </label>
        </div>
        <button type="submit" disabled={busy} className="btn mt-6 rounded-full bg-gold px-6 py-3 text-sm text-ink">
          {busy ? "Running rail…" : "Publish event"}
        </button>
      </form>

      {eventMeta ? (
        <motion.article initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="glass mt-6 rounded-3xl p-6">
          <p className="text-xs uppercase text-gold">1 · Event</p>
          <p className="mt-2 text-sm">
            {eventMeta.eventType} from {eventMeta.source} on contract {eventMeta.contractId}. This is only the doorbell. Amounts stay in the ledger.
          </p>
        </motion.article>
      ) : null}

      {caseRow ? (
        <motion.article initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="glass mt-4 rounded-3xl p-6">
          <p className="text-xs uppercase text-gold">2 · Detect</p>
          <p className="mt-2 font-display text-2xl text-pine">{caseRow.customer_name}</p>
          <p className="text-sm text-ink/55">{caseRow.contract_number}</p>
                    <div className="mt-4 grid gap-3 md:grid-cols-3">
            <p>Expected <Money value={caseRow.expected_amount} /></p>
            <p>Actual <Money value={caseRow.actual_amount} /></p>
            <p>Variance <Money value={caseRow.variance_amount} tone="clay" /></p>
          </div>
          <p className="mt-3 text-sm text-ink/70">{caseRow.notes}</p>
        </motion.article>
      ) : null}

      {investigation ? (
        <motion.article initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="glass mt-4 rounded-3xl p-6">
          <p className="text-xs uppercase text-gold">3 · Investigate</p>
          <p className="mt-2 text-xs text-ink/50">
            {investigation.started_at ? `Opened ${ist(investigation.started_at)} IST` : ""}
            {investigation.completed_at ? ` · Closed ${ist(investigation.completed_at)} IST` : ""}
          </p>
          <p className="mt-2 text-sm leading-7">{investigation.root_cause || "Agents finished. Root cause pending text."}</p>
          <div className="mt-4 grid gap-2 md:grid-cols-2">
            {(investigation.agent_runs || []).map((run) => (
              <p key={run.id} className="text-sm text-ink/60">
                {run.agent_name} · {run.status}
              </p>
            ))}
          </div>
        </motion.article>
      ) : null}

            {investigation ? (
        <motion.article initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="glass mt-4 rounded-3xl p-6">
          <p className="text-xs uppercase text-gold">4 · Approve</p>
          <p className="mt-2 text-sm text-ink/70">Signed in as {getRole() || "unknown"}. Only finance_manager can post the adjustment.</p>
          {note ? <p className="mt-3 text-sm text-pine">{note}</p> : null}
          {canDecide ? (
            <div className="mt-4 flex flex-wrap gap-3">
              <button
                type="button"
                disabled={decisionBusy || decided}
                onClick={(event) => {
                  event.preventDefault();
                  event.stopPropagation();
                  void decide("approve");
                }}
                className="btn rounded-full bg-gold px-6 py-3 text-ink"
              >
                {decisionBusy ? "Posting adjustment…" : decided ? "Decided" : "Approve"}
              </button>
              <button
                type="button"
                disabled={decisionBusy || decided}
                onClick={(event) => {
                  event.preventDefault();
                  event.stopPropagation();
                  void decide("reject");
                }}
                className="btn rounded-full border border-clay px-6 py-3 text-clay"
              >
                Reject
              </button>
            </div>
          ) : (
            <p className="mt-3 text-sm text-clay">Sign out, then sign in as manager@revenueguard.ai / manager123.</p>
          )}
        </motion.article>
      ) : null}

        {investigation && decided ? (
        <motion.article initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="panel mt-4 rounded-3xl p-6">
          <p className="text-xs font-medium uppercase tracking-wide text-gold">5 · Recover</p>
          <p className="mt-3 text-sm text-ink">{note}</p>
          {(investigation.recovery_actions || []).map((row) => (
            <p key={row.id} className="mt-2 text-sm text-ink">
              {row.status === "executed"
                ? `Billing adjustment posted · ${money(row.recommended_amount)} · executed`
                : row.status === "rejected"
                  ? "Rejected · billing left unchanged"
                  : `${row.action_type} · ${money(row.recommended_amount)} · ${row.status}`}
            </p>
          ))}
        </motion.article>
      ) : null}
    </Shell>
  );
}