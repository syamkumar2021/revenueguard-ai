"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { motion } from "motion/react";
import { api, setSession } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("manager@revenueguard.ai");
  const [password, setPassword] = useState("manager123");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const data = await api<{ access_token: string; role: string }>("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      setSession(data.access_token, data.role);
      router.push("/dashboard");
    } catch {
      setError("Sign-in failed. Use manager@revenueguard.ai / manager123");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center px-6">
      <motion.form
        onSubmit={onSubmit}
        initial={{ opacity: 0, y: 18 }}
        animate={{ opacity: 1, y: 0 }}
        className="glass w-full max-w-md rounded-[2rem] p-10"
      >
        <p className="text-[11px] tracking-[0.3em] text-gold uppercase">Contract-to-cash</p>
        <h1 className="font-display mt-3 text-4xl text-pine">RevenueGuard</h1>
        <p className="mt-3 text-sm text-ink/65">Protect revenue already earned. Numbers stay in the engine.</p>
        <label className="mt-8 block text-xs uppercase tracking-wide text-ink/45">Email</label>
        <input
          className="mt-2 w-full rounded-2xl border border-white/70 bg-white/55 px-4 py-3 outline-none"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
        <label className="mt-4 block text-xs uppercase tracking-wide text-ink/45">Password</label>
        <input
          type="password"
          className="mt-2 w-full rounded-2xl border border-white/70 bg-white/55 px-4 py-3 outline-none"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        {error ? <p className="mt-3 text-sm text-clay">{error}</p> : null}
        <button disabled={busy} className="btn mt-6 w-full rounded-full bg-pine py-3 text-paper">
          {busy ? "Entering…" : "Enter desk"}
        </button>
      </motion.form>
    </div>
  );
}