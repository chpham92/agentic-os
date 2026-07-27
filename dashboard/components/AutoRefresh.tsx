"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

// Makes the Agent Log genuinely "live" without any realtime infrastructure:
// re-runs the server component on an interval so newly-written runs/approvals
// appear. Kept intentionally slow (server-render + Supabase read each tick) and
// pauses when the tab is hidden so a backgrounded dashboard isn't polling.
export default function AutoRefresh({ seconds = 20 }: { seconds?: number }) {
  const router = useRouter();
  useEffect(() => {
    const tick = () => {
      if (document.visibilityState === "visible") router.refresh();
    };
    const id = setInterval(tick, Math.max(5, seconds) * 1000);
    return () => clearInterval(id);
  }, [router, seconds]);
  return null;
}
