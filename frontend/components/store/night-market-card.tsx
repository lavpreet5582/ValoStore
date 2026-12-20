"use client";

import type { StoreOffer } from "@/lib/api";
import { StoreCard } from "@/components/store/store-card";
import { cn } from "@/lib/utils";

export function NightMarketCard({
  offer,
  wishlisted,
  onPreview,
}: {
  offer: StoreOffer;
  wishlisted?: boolean;
  onPreview?: (offer: StoreOffer) => void;
}) {
  return (
    <StoreCard
      offer={offer}
      wishlisted={wishlisted}
      onPreview={onPreview}
      className={cn(
        "border-primary/30",
        "before:pointer-events-none before:absolute before:inset-0 before:bg-gradient-to-br before:from-primary/10 before:via-transparent before:to-purple-500/10"
      )}
    />
  );
}
