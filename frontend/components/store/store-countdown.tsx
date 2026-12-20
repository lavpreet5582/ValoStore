"use client";

import { useEffect, useState } from "react";

function remaining(expiration: string): { expired: boolean; label: string } {
  const diff = new Date(expiration).getTime() - Date.now();
  if (diff <= 0) return { expired: true, label: "Expired" };
  const s = Math.floor(diff / 1000);
  const d = Math.floor(s / 86400);
  const h = Math.floor((s % 86400) / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  if (d > 0) return { expired: false, label: `${d}d ${h}h ${m}m` };
  if (h > 0) return { expired: false, label: `${h}h ${m}m ${sec}s` };
  return { expired: false, label: `${m}m ${sec}s` };
}

export function StoreCountdown({ expirationTime }: { expirationTime: string }) {
  const [label, setLabel] = useState(() => remaining(expirationTime));

  useEffect(() => {
    const id = setInterval(() => setLabel(remaining(expirationTime)), 1000);
    return () => clearInterval(id);
  }, [expirationTime]);

  return (
    <span
      className={`text-xs font-medium tabular-nums ${
        label.expired ? "text-muted-foreground" : "text-primary"
      }`}
    >
      {label.expired ? "Expired" : `Ends in ${label.label}`}
    </span>
  );
}
