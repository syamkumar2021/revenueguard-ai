"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import { motion } from "motion/react";
import { clearToken, getToken } from "@/lib/api";

const links = [
  { href: "/dashboard", label: "Tower" },
  { href: "/variances", label: "Cases" },
  { href: "/queue", label: "Approvals" },
  { href: "/ask", label: "Desk" },
];

export default function Shell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();

  useEffect(() => {
    if (!getToken()) router.replace("/");
  }, [router]);

  return (
    <div className="min-h-screen px-4 py-5 lg:px-10">
      <header className="glass mb-6 flex flex-wrap items-center justify-between gap-4 rounded-[1.6rem] px-5 py-4">
        <div>
          <p className="text-[10px] tracking-[0.32em] text-gold uppercase">RevenueGuard AI</p>
          <h1 className="font-display text-2xl text-pine">Private ledger desk</h1>
        </div>
        <nav className="flex flex-wrap items-center gap-1">
          {links.map((link) => {
            const active = pathname.startsWith(link.href);
            return (
              <Link key={link.href} href={link.href} className="relative rounded-full px-4 py-2 text-sm">
                {active ? (
                  <motion.span
                    layoutId="nav-pill"
                    className="absolute inset-0 rounded-full bg-pine"
                    transition={{ type: "spring", stiffness: 380, damping: 30 }}
                  />
                ) : null}
                <span className={`relative z-10 ${active ? "text-paper" : "text-ink/65"}`}>{link.label}</span>
              </Link>
            );
          })}
          <button
            className="btn ml-2 text-sm text-clay"
            onClick={() => {
              clearToken();
              router.push("/");
            }}
          >
            Sign out
          </button>
        </nav>
      </header>
      <motion.main initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.28 }}>
        {children}
      </motion.main>
    </div>
  );
}