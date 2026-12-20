"use client";

import { useMemo, useState } from "react";
import {
  getNightMarket,
  getWishlist,
  type StoreOffer,
  type StoreResponse,
} from "@/lib/api";
import { useAsyncData, useAuth } from "@/lib/hooks";
import { RequireAuth } from "@/components/store/require-auth";
import { ProviderStatus } from "@/components/store/provider-status";
import { StoreGrid, StoreGridSkeleton } from "@/components/store/store-grid";
import { NightMarketCard } from "@/components/store/night-market-card";
import { SkinPreviewModal } from "@/components/store/skin-preview-modal";

function NightMarket() {
  const { authenticated } = useAuth();
  const [preview, setPreview] = useState<StoreOffer | null>(null);

  const store = useAsyncData<StoreResponse | null>(
    () => (authenticated ? getNightMarket() : Promise.resolve(null)),
    [authenticated]
  );
  const wishlist = useAsyncData(
    () => (authenticated ? getWishlist() : Promise.resolve([])),
    [authenticated]
  );

  const wishlistSet = useMemo(
    () => new Set((wishlist.data ?? []).map((i) => i.skin_uuid)),
    [wishlist.data]
  );

  return (
    <main className="mx-auto flex w-full max-w-6xl flex-col gap-6 px-4 py-8 sm:px-6">
      <header className="flex flex-col gap-2">
        <h1 className="text-3xl font-bold">Night Market</h1>
        <p className="text-muted-foreground">
          Deep-discount rotating offers. When real data is connected this will
          reflect your actual Night Market.
        </p>
        {store.data && (
          <ProviderStatus
            provider={store.data.provider}
            isMock={store.data.is_mock_data}
          />
        )}
      </header>

      {store.loading ? (
        <StoreGridSkeleton count={6} />
      ) : store.error ? (
        <div className="rounded-xl border border-destructive/40 bg-destructive/10 p-6 text-sm text-destructive">
          {store.error}
        </div>
      ) : (
        <StoreGrid
          offers={store.data?.offers ?? []}
          wishlistSet={wishlistSet}
          onPreview={(o) => setPreview(o)}
          emptyMessage="Night Market is not available right now."
          renderCard={(offer, wishlisted) => (
            <NightMarketCard
              offer={offer}
              wishlisted={wishlisted}
              onPreview={(o) => setPreview(o)}
            />
          )}
        />
      )}

      <SkinPreviewModal
        skinUuid={preview?.skin_uuid ?? null}
        wishlisted={preview ? wishlistSet.has(preview.skin_uuid) : undefined}
        onClose={() => setPreview(null)}
      />
    </main>
  );
}

export default function NightMarketPage() {
  return (
    <RequireAuth>
      <NightMarket />
    </RequireAuth>
  );
}
