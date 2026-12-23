"use client";

export default function Toast({
  message,
  tone = "ok",
}: {
  message: string;
  tone?: "ok" | "warn";
}) {
  if (!message) return null;
  return (
        <div
        role="status"
        className={`mt-3 rounded-2xl px-4 py-3 text-sm ${
            tone === "warn" ? "bg-clay/10 text-clay" : "bg-pine/10 text-pine"
        }`}
        >
        {message}
        </div>
  );
}