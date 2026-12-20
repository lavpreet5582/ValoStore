"use client";

import { Coins } from "lucide-react";
import { getWallet } from "@/lib/api";
import { useAsyncData } from "@/lib/hooks";
import { Skeleton } from "@/components/ui/skeleton";

export function CurrencyBalance() {
  const { data, loading } = useAsyncData(getWallet, []);

  if (loading) return <Skeleton className="h-10 w-40" />;
  if (!data) return null;

  return (
    <div className="flex items-center gap-2 rounded-lg border bg-card px-3 py-2">
      <Coins className="h-4 w-4 text-primary" />
      {data.vp_balance != null ? (
        <span className="text-sm font-semibold">
          {data.vp_balance.toLocaleString()} {data.currency}
        </span>
      ) : (
        <span className="text-sm text-muted-foreground">{data.note ?? "VP balance unavailable"}</span>
      )}
    </div>
  );
}
