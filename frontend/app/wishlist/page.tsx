"use client";

import { useMemo, useState } from "react";
import { Search } from "lucide-react";
import { getWishlist, type WishlistItem } from "@/lib/api";
import { useAsyncData, useAuth } from "@/lib/hooks";
import { RequireAuth } from "@/components/store/require-auth";
import { WishlistButton } from "@/components/store/wishlist-button";
import { SkinPreviewModal } from "@/components/store/skin-preview-modal";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";

function Wishlist() {
  const { authenticated } = useAuth();
  const [query, setQuery] = useState("");
  const [previewUuid, setPreviewUuid] = useState<string | null>(null);

  const { data, loading, error, reload } = useAsyncData<WishlistItem[]>(
    () => (authenticated ? getWishlist() : Promise.resolve([])),
    [authenticated]
  );

  const items = useMemo(() => {
    const q = query.trim().toLowerCase();
    const all = data ?? [];
    if (!q) return all;
    return all.filter(
      (i) =>
        (i.skin_name ?? "").toLowerCase().includes(q) ||
        i.skin_uuid.toLowerCase().includes(q)
    );
  }, [data, query]);

  return (
    <main className="mx-auto flex w-full max-w-6xl flex-col gap-6 px-4 py-8 sm:px-6">
      <header className="flex flex-col gap-2">
        <h1 className="text-3xl font-bold">Wishlist</h1>
        <p className="text-muted-foreground">
          Skins you&apos;re watching. Items marked “in offers” match skins in
          your recorded store entries.
        </p>
      </header>

      <div className="relative max-w-sm">
        <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
        <Input
          placeholder="Search wishlist…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          className="pl-9"
        />
      </div>

      {loading ? (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4 lg:grid-cols-6">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-36 w-full" />
          ))}
        </div>
      ) : error ? (
        <div className="rounded-xl border border-destructive/40 bg-destructive/10 p-6 text-sm text-destructive">
          {error}
        </div>
      ) : items.length === 0 ? (
        <div className="rounded-xl border border-dashed p-10 text-center text-muted-foreground">
          {query
            ? "No wishlist items match your search."
            : "Your wishlist is empty. Tap the heart on any skin to add it."}
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4 lg:grid-cols-6">
          {items.map((item) => (
            <div
              key={item.skin_uuid}
              className="flex flex-col items-center gap-2 rounded-lg border p-3 text-center transition-colors hover:bg-accent"
            >
              <button
                type="button"
                onClick={() => setPreviewUuid(item.skin_uuid)}
                className="flex flex-col items-center gap-2"
              >
                {item.display_icon ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={item.display_icon}
                    alt={item.skin_name ?? "Skin"}
                    className="h-16 w-16 object-contain"
                  />
                ) : (
                  <div className="h-16 w-16 rounded bg-secondary" />
                )}
                <span className="text-xs font-medium">
                  {item.skin_name ?? item.skin_uuid}
                </span>
              </button>
              {item.matched_in_entries && (
                <span className="rounded-full bg-primary/15 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-primary">
                  In your offers
                </span>
              )}
              <WishlistButton
                skinUuid={item.skin_uuid}
                skinName={item.skin_name}
                displayIcon={item.display_icon}
                contentTier={item.content_tier}
                wishlisted
                onChanged={(added) => {
                  if (!added) reload();
                }}
              />
            </div>
          ))}
        </div>
      )}

      <SkinPreviewModal
        skinUuid={previewUuid}
        onClose={() => setPreviewUuid(null)}
      />
    </main>
  );
}

export default function WishlistPage() {
  return (
    <RequireAuth>
      <Wishlist />
    </RequireAuth>
  );
}
