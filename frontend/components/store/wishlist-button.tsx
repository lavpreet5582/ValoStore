"use client";

import { useEffect, useState } from "react";
import { Heart } from "lucide-react";
import { cn } from "@/lib/utils";
import { addWishlistItem, removeWishlistItem } from "@/lib/api";

export function WishlistButton({
  skinUuid,
  skinName,
  displayIcon,
  contentTier,
  wishlisted,
  onChanged,
  className,
}: {
  skinUuid: string;
  skinName?: string | null;
  displayIcon?: string | null;
  contentTier?: string | null;
  wishlisted?: boolean;
  onChanged?: (added: boolean) => void;
  className?: string;
}) {
  const [active, setActive] = useState(wishlisted ?? false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (wishlisted !== undefined) setActive(wishlisted);
  }, [wishlisted]);

  async function toggle() {
    if (busy) return;
    setBusy(true);
    setError(null);
    const next = !active;
    try {
      if (next) {
        await addWishlistItem({
          skin_uuid: skinUuid,
          skin_name: skinName ?? null,
          display_icon: displayIcon ?? null,
          content_tier: contentTier ?? null,
        });
      } else {
        await removeWishlistItem(skinUuid);
      }
      setActive(next);
      onChanged?.(next);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <button
      type="button"
      onClick={toggle}
      disabled={busy}
      aria-label={active ? "Remove from wishlist" : "Add to wishlist"}
      title={error ?? (active ? "In wishlist" : "Add to wishlist")}
      className={cn(
        "rounded-md p-1.5 transition-colors hover:bg-accent disabled:opacity-50",
        active ? "text-primary" : "text-muted-foreground hover:text-primary",
        className
      )}
    >
      <Heart className={cn("h-4 w-4", active && "fill-current")} />
    </button>
  );
}
