"use client";

export default function Money({
  value,
  tone = "ink",
}: {
  value: string | number;
  tone?: "ink" | "clay" | "pine";
}) {
  const text = Number(value || 0).toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  });
  const color = tone === "clay" ? "text-clay" : tone === "pine" ? "text-pine" : "text-ink";
  return <span className={`money ${color}`}>{text}</span>;
}