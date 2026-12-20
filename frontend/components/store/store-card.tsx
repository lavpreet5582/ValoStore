"use client";

import type { StoreOffer } from "@/lib/api";
import { StoreCountdown } from "@/components/store/store-countdown";
import { WishlistButton } from "@/components/store/wishlist-button";
import { cn } from "@/lib/utils";

const TIER_STYLES: Record<string, string> = {
  select: "border-slate-400/40 text-slate-300",
  deluxe: "border-sky-400/40 text-sky-300",
  premium: "border-blue-400/40 text-blue-300",
  exclusive: "border-primary/60 text-primary",
  ultra: "border-amber-400/60 text-amber-300",
};

function tierStyle(tier: string | null): string {
  const key = (tier ?? "").toLowerCase();
  return TIER_STYLES[key] ?? "border-border text-muted-foreground";
}

export function StoreCard({
  offer,
  wishlisted,
  onPreview,
  className,
}: {
  offer: StoreOffer;
  wishlisted?: boolean;
  onPreview?: (offer: StoreOffer) => void;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "group relative flex flex-col overflow-hidden rounded-xl border bg-card transition-colors hover:border-primary/50",
        className
      )}
    >
      <button
        type="button"
        onClick={() => onPreview?.(offer)}
        className="relative flex h-40 w-full items-center justify-center bg-gradient-to-b from-secondary/60 to-transparent p-4"
        aria-label={`Preview ${offer.skin_name ?? "skin"}`}
      >
        {offer.display_icon ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={offer.display_icon}
            alt={offer.skin_name ?? "Skin"}
            className="h-28 w-28 object-contain transition-transform group-hover:scale-105"
          />
        ) : (
          <span className="text-muted-foreground">No image</span>
        )}
        {offer.discount_percentage > 0 && (
          <span className="absolute left-3 top-3 rounded bg-primary px-2 py-0.5 text-xs font-bold text-primary-foreground">
            -{offer.discount_percentage}%
          </span>
        )}
        {offer.source === "mock" && (
          <span className="absolute right-3 top-3 rounded bg-black/50 px-2 py-0.5 text-[10px] font-medium uppercase tracking-wide text-amber-300">
            Sample
          </span>
        )}
      </button>

      <div className="flex flex-1 flex-col gap-2 p-4">
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <h3 className="truncate font-semibold">{offer.skin_name ?? "Unknown skin"}</h3>
            {offer.weapon_name && (
              <p className="truncate text-xs text-muted-foreground">
                {offer.weapon_name}
              </p>
            )}
          </div>
          <WishlistButton
            skinUuid={offer.skin_uuid}
            skinName={offer.skin_name}
            displayIcon={offer.display_icon}
            contentTier={offer.content_tier}
            wishlisted={wishlisted}
          />
        </div>

        <div className="flex items-center gap-2">
          {offer.content_tier && (
            <span
              className={cn(
                "rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide",
                tierStyle(offer.content_tier)
              )}
            >
              {offer.content_tier}
            </span>
          )}
          <StoreCountdown expirationTime={offer.expiration_time} />
        </div>

        <div className="mt-auto flex items-baseline gap-2 pt-1">
          <span className="text-lg font-bold text-primary">
            {offer.discounted_price.toLocaleString()}
          </span>
          <span className="text-sm text-muted-foreground line-through">
            {offer.original_price.toLocaleString()}
          </span>
          <span className="text-xs text-muted-foreground">{offer.currency}</span>
        </div>
      </div>
    </div>
  );
}
