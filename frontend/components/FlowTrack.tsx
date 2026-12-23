"use client";

import { motion } from "motion/react";

const STEPS = ["Event", "Detect", "Investigate", "Approve", "Recover"];

export default function FlowTrack({ active = "" }: { active?: string }) {
  const current = STEPS.findIndex((step) => step.toLowerCase() === active.toLowerCase());
  const live = current >= 0;
  const fill = live ? current / (STEPS.length - 1) : 0;

  return (
    <div className={`glass mb-6 rounded-[1.6rem] px-6 py-5 ${live ? "" : "opacity-55"}`}>
      <div className="relative mx-auto max-w-4xl">
        <div className="absolute top-4 right-[10%] left-[10%] h-[2px] rounded-full bg-mist" />
        <motion.div
          className="absolute top-4 left-[10%] h-[2px] origin-left rounded-full bg-gold"
          initial={false}
          animate={{ scaleX: fill }}
          style={{ width: "80%" }}
          transition={{ duration: 0.4, ease: "easeOut" }}
        />
        <div className="relative grid grid-cols-5">
          {STEPS.map((step, index) => {
            const on = live && index <= current;
            const here = live && index === current;
            return (
              <div key={step} className="flex flex-col items-center gap-2">
                <span
                  className={`grid h-8 w-8 place-items-center rounded-full text-xs font-medium ${
                    here ? "bg-gold text-ink" : on ? "bg-pine text-paper" : "bg-mist text-ink/50"
                  }`}
                >
                  {index + 1}
                </span>
                <span className={`text-xs font-medium ${on ? "text-pine" : "text-ink/50"}`}>{step}</span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}