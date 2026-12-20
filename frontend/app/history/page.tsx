"use client";

import { useState } from "react";
import {
  getStoreHistory,
  type StoreHistoryPage,
  type StoreHistoryQuery,
} from "@/lib/api";
import { useAsyncData, useAuth } from "@/lib/hooks";
import { RequireAuth } from "@/components/store/require-auth";
import { ManualEntryForm } from "@/components/store/manual-entry-form";
import { ProviderStatus } from "@/components/store/provider-status";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";

const PAGE_SIZE = 10;

function History() {
  const { authenticated } = useAuth();
  const [filters, setFilters] = useState<StoreHistoryQuery>({ page: 1 });

  const { data, loading, error, reload } = useAsyncData<StoreHistoryPage>(
    () =>
      authenticated
        ? getStoreHistory({ ...filters, page_size: PAGE_SIZE })
        : Promise.resolve({ items: [], total: 0, page: 1, page_size: PAGE_SIZE }),
    [authenticated, filters]
  );

  const totalPages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;

  function setFilter(patch: Partial<StoreHistoryQuery>) {
    setFilters((f) => ({ ...f, ...patch, page: 1 }));
  }

  return (
    <main className="mx-auto flex w-full max-w-5xl flex-col gap-6 px-4 py-8 sm:px-6">
      <header className="flex flex-col gap-2">
        <h1 className="text-3xl font-bold">Store History</h1>
        <p className="text-muted-foreground">
          Immutable snapshots of store offers captured per rotation. Mock and
          manual providers are labelled separately.
        </p>
      </header>

      <ManualEntryForm onAdded={() => reload()} />

      <div className="flex flex-wrap items-end gap-3 rounded-xl border bg-card p-4">
        <div className="flex flex-col gap-1">
          <Label className="text-xs">Market</Label>
          <select
            value={filters.market_type ?? ""}
            onChange={(e) => setFilter({ market_type: e.target.value || undefined })}
            className="h-9 rounded-md border border-input bg-background px-3 text-sm"
          >
            <option value="">All markets</option>
            <option value="daily">Daily</option>
            <option value="night_market">Night Market</option>
            <option value="bundles">Bundles</option>
          </select>
        </div>
        <div className="flex flex-col gap-1">
          <Label className="text-xs">From</Label>
          <Input
            type="date"
            value={filters.date_from?.slice(0, 10) ?? ""}
            onChange={(e) =>
              setFilter({ date_from: e.target.value ? `${e.target.value}T00:00:00Z` : undefined })
            }
            className="w-40"
          />
        </div>
        <div className="flex flex-col gap-1">
          <Label className="text-xs">To</Label>
          <Input
            type="date"
            value={filters.date_to?.slice(0, 10) ?? ""}
            onChange={(e) =>
              setFilter({ date_to: e.target.value ? `${e.target.value}T23:59:59Z` : undefined })
            }
            className="w-40"
          />
        </div>
        {(filters.market_type || filters.date_from || filters.date_to) && (
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setFilters({ page: 1 })}
          >
            Clear filters
          </Button>
        )}
      </div>

      {loading ? (
        <div className="flex flex-col gap-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-28 w-full" />
          ))}
        </div>
      ) : error ? (
        <div className="rounded-xl border border-destructive/40 bg-destructive/10 p-6 text-sm text-destructive">
          {error}
        </div>
      ) : !data || data.items.length === 0 ? (
        <div className="rounded-xl border border-dashed p-10 text-center text-muted-foreground">
          No store snapshots yet. Visit the daily store or night market to
          capture one.
        </div>
      ) : (
        <>
          <ul className="flex flex-col gap-4">
            {data.items.map((snap) => (
              <li key={snap.id} className="rounded-xl border bg-card p-4">
                <div className="mb-3 flex flex-wrap items-center gap-3">
                  <ProviderStatus provider={snap.provider} isMock={snap.is_mock_data} />
                  <span className="rounded-full bg-secondary px-2.5 py-0.5 text-xs font-medium capitalize">
                    {snap.market_type.replace("_", " ")}
                  </span>
                  <span className="text-xs text-muted-foreground">
                    {snap.rotation_id} · captured{" "}
                    {new Date(snap.captured_at).toLocaleString()}
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                  {snap.offers.map((o) => (
                    <div
                      key={o.skin_uuid}
                      className="flex items-center gap-2 rounded-lg bg-secondary/40 p-2"
                    >
                      {o.display_icon ? (
                        // eslint-disable-next-line @next/next/no-img-element
                        <img
                          src={o.display_icon}
                          alt={o.skin_name ?? "Skin"}
                          className="h-9 w-9 shrink-0 object-contain"
                        />
                      ) : (
                        <div className="h-9 w-9 shrink-0 rounded bg-secondary" />
                      )}
                      <div className="min-w-0">
                        <p className="truncate text-xs font-medium">
                          {o.skin_name ?? o.skin_uuid}
                        </p>
                        <p className="text-[11px] text-muted-foreground">
                          {o.discounted_price.toLocaleString()} {o.currency}
                          {o.discount_percentage > 0 &&
                            ` · -${o.discount_percentage}%`}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              </li>
            ))}
          </ul>

          {totalPages > 1 && (
            <div className="flex items-center justify-center gap-3">
              <Button
                variant="outline"
                size="sm"
                disabled={(filters.page ?? 1) <= 1}
                onClick={() =>
                  setFilters((f) => ({ ...f, page: (f.page ?? 1) - 1 }))
                }
              >
                ← Prev
              </Button>
              <span className="text-sm text-muted-foreground">
                Page {filters.page ?? 1} of {totalPages} · {data.total} snapshots
              </span>
              <Button
                variant="outline"
                size="sm"
                disabled={(filters.page ?? 1) >= totalPages}
                onClick={() =>
                  setFilters((f) => ({ ...f, page: (f.page ?? 1) + 1 }))
                }
              >
                Next →
              </Button>
            </div>
          )}
        </>
      )}
    </main>
  );
}

export default function HistoryPage() {
  return (
    <RequireAuth>
      <History />
    </RequireAuth>
  );
}
