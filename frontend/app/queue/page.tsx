"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "motion/react";
import Shell from "@/components/Shell";
import FlowTrack from "@/components/FlowTrack";
import { api } from "@/lib/api";

type Item = {
  id: number;
  customer_name: string;
  contract_number: string;
  variance_amount: string | number;
  status: string;
  severity: string;
};

export default function QueuePage() {
  const [rows, setRows] = useState<Item[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api<{ items: Item[] }>("/api/variances")
      .then((data) =>
        setRows(
          (data.items || []).filter((row) =>
            ["detected", "investigating", "pending_approval"].includes(row.status),
          ),
        ),
      )
      .catch(() => setError("Could not load approval queue."));
  }, []);

  return (
    <Shell>
      <FlowTrack active="" />
      <p className="text-[11px] tracking-[0.28em] text-gold uppercase">Human approval</p>
      <h2 className="font-display mt-2 text-4xl text-pine">Pending cases</h2>
      <p className="mt-2 text-sm text-ink/60">Open a case, run investigation, then approve or reject as manager.</p>
      {error ? <p className="mt-4 text-clay">{error}</p> : null}
      <div className="mt-8 grid gap-4">
        {rows.map((row, index) => (
          <motion.article
            key={row.id}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.04 }}
            className="glass flex flex-wrap items-center justify-between gap-3 rounded-3xl p-5"
          >
            <div>
              <p className="font-display text-2xl text-pine">{row.customer_name}</p>
              <p className="text-sm text-ink/55">
                {row.contract_number} · {row.status} · {row.severity}
              </p>
            </div>
            <p className="text-clay">{Number(row.variance_amount).toLocaleString()}</p>
            <Link href={`/variances/${row.id}`} className="btn rounded-full bg-gold px-4 py-2 text-sm text-ink">
              Continue
            </Link>
          </motion.article>
        ))}
        {rows.length === 0 ? <p className="text-sm text-ink/50">No pending cases.</p> : null}
      </div>
    </Shell>
  );
}