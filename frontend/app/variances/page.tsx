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
  severity: string;
  status: string;
};

export default function VariancesPage() {
  const [rows, setRows] = useState<Item[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api<{ items: Item[] }>("/api/variances")
      .then((data) => setRows(data.items || []))
      .catch(() => setError("Could not load cases. Load demo data from Tower first."))
      .finally(() => setLoading(false));
  }, []);

  return (
    <Shell>
      <FlowTrack active="" />
      <p className="text-[11px] tracking-[0.28em] text-gold uppercase">Case ledger</p>
      <h2 className="font-display mt-2 text-4xl text-pine">Variances</h2>
      {error ? <p className="mt-4 text-clay">{error}</p> : null}
      {loading ? <p className="mt-6 text-ink/50">Loading cases…</p> : null}
      <div className="mt-8 grid gap-4">
        {rows.map((row, index) => (
          <motion.article
            key={row.id}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.04 }}
            className="glass rounded-3xl p-5"
          >
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="font-display text-2xl text-pine">{row.customer_name}</p>
                <p className="text-sm text-ink/55">{row.contract_number}</p>
              </div>
              <div className="text-right">
                <p className="text-xl text-clay">{Number(row.variance_amount).toLocaleString()}</p>
                <p className="text-xs uppercase text-ink/45">
                  {row.severity} · {row.status}
                </p>
              </div>
              <Link href={`/variances/${row.id}`} className="btn rounded-full border border-pine px-4 py-2 text-sm text-pine">
                {["detected", "investigating", "pending_approval"].includes(row.status) ? "Open pending case" : "View history"}
              </Link>
            </div>
          </motion.article>
        ))}
        {!loading && rows.length === 0 ? (
          <p className="text-sm text-ink/50">No cases yet. Load demo data, then publish an event.</p>
        ) : null}
      </div>
    </Shell>
  );
}