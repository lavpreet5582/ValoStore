"use client";

import type { ReactNode } from "react";
import type { StoreOffer } from "@/lib/api";
import { StoreCard } from "@/components/store/store-card";
import { Skeleton } from "@/components/ui/skeleton";

export function StoreGrid({
  offers,
  renderCard,
  wishlistSet,
  onPreview,
  emptyMessage = "No offers available right now.",
}: {
  offers: StoreOffer[];
  renderCard?: (offer: StoreOffer, wishlisted?: boolean) => ReactNode;
  wishlistSet?: Set<string>;
  onPreview?: (offer: StoreOffer) => void;
  emptyMessage?: string;
}) {
  if (offers.length === 0) {
    return (
      <div className="rounded-xl border border-dashed p-10 text-center text-muted-foreground">
        {emptyMessage}
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {offers.map((offer) =>
        renderCard ? (
          <div key={offer.skin_uuid + offer.entry_id}>{renderCard(offer, wishlistSet?.has(offer.skin_uuid))}</div>
        ) : (
          <StoreCard
            key={offer.skin_uuid + offer.entry_id}
            offer={offer}
            wishlisted={wishlistSet?.has(offer.skin_uuid)}
            onPreview={onPreview}
          />
        )
      )}
    </div>
  );
}

export function StoreGridSkeleton({ count = 4 }: { count?: number }) {
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="flex flex-col gap-3 rounded-xl border p-4">
          <Skeleton className="h-40 w-full" />
          <Skeleton className="h-4 w-2/3" />
          <Skeleton className="h-3 w-1/3" />
          <Skeleton className="h-6 w-1/2" />
        </div>
      ))}
    </div>
  );
}
