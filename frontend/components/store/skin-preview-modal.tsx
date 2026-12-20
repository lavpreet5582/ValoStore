"use client";

import { useEffect } from "react";
import { X } from "lucide-react";
import { getValorantSkin, type ValorantSkinDetail } from "@/lib/api";
import { useAsyncData } from "@/lib/hooks";
import { WishlistButton } from "@/components/store/wishlist-button";

export function SkinPreviewModal({
  skinUuid,
  wishlisted,
  onClose,
}: {
  skinUuid: string | null;
  wishlisted?: boolean;
  onClose: () => void;
}) {
  const open = skinUuid !== null;
  const { data: skin, loading, error } = useAsyncData<ValorantSkinDetail | null>(
    () => (skinUuid ? getValorantSkin(skinUuid) : Promise.resolve(null)),
    [skinUuid]
  );

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-[60] flex items-center justify-center bg-black/70 p-4"
      onClick={onClose}
    >
      <div
        className="relative w-full max-w-md rounded-xl border bg-card p-6"
        onClick={(e) => e.stopPropagation()}
      >
        <button
          onClick={onClose}
          aria-label="Close"
          className="absolute right-3 top-3 rounded-md p-1 text-muted-foreground hover:bg-accent"
        >
          <X className="h-4 w-4" />
        </button>

        {loading && (
          <div className="flex h-64 items-center justify-center">
            <div className="h-10 w-10 animate-spin rounded-full border-2 border-primary border-t-transparent" />
          </div>
        )}
        {error && <p className="text-sm text-destructive">{error}</p>}
        {skin && (
          <div className="flex flex-col items-center gap-4 text-center">
            {skin.displayIcon && (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={skin.displayIcon}
                alt={skin.displayName ?? "Skin"}
                className="h-40 w-40 object-contain"
              />
            )}
            <div>
              <h3 className="text-xl font-bold">{skin.displayName}</h3>
              {skin.contentTier?.displayName && (
                <p className="text-sm text-muted-foreground">
                  {skin.contentTier.displayName}
                  {skin.contentTier.estimatedPriceVp != null &&
                    ` · ~${skin.contentTier.estimatedPriceVp.toLocaleString()} VP`}
                </p>
              )}
            </div>
            <div className="flex gap-6 text-sm text-muted-foreground">
              <span>{skin.chromas.length} chromas</span>
              <span>{skin.levels.length} levels</span>
            </div>
            {skin.chromas[0]?.fullRender && (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={skin.chromas[0].fullRender}
                alt=""
                className="h-24 w-24 rounded-lg object-cover"
              />
            )}
            <WishlistButton
              skinUuid={skin.uuid}
              skinName={skin.displayName}
              displayIcon={skin.displayIcon}
              contentTier={skin.contentTier?.devName ?? skin.contentTier?.displayName ?? null}
              wishlisted={wishlisted}
              className="text-base"
            />
          </div>
        )}
      </div>
    </div>
  );
}
