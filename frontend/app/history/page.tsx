"use client";

import { getStoreHistory, type StoreEntry } from "@/lib/api";
import { useAsyncData, useAuth } from "@/lib/hooks";
import { RequireAuth } from "@/components/store/require-auth";
import { StoreHistory } from "@/components/store/store-history";
import { ManualEntryForm } from "@/components/store/manual-entry-form";
import { Skeleton } from "@/components/ui/skeleton";

function History() {
  const { authenticated } = useAuth();
  const { data, loading, error, reload, setData } = useAsyncData<StoreEntry[]>(
    () => (authenticated ? getStoreHistory() : Promise.resolve([])),
    [authenticated]
  );

  return (
    <main className="mx-auto flex w-full max-w-4xl flex-col gap-6 px-4 py-8 sm:px-6">
      <header className="flex flex-col gap-2">
        <h1 className="text-3xl font-bold">Store History</h1>
        <p className="text-muted-foreground">
          Offers you&apos;ve recorded. With the manual provider these entries
          are what appear in your daily store.
        </p>
      </header>

      <ManualEntryForm
        onAdded={(entry) => setData((prev) => [entry, ...(prev ?? [])])}
      />

      {loading ? (
        <div className="flex flex-col gap-3">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-20 w-full" />
          ))}
        </div>
      ) : error ? (
        <div className="rounded-xl border border-destructive/40 bg-destructive/10 p-6 text-sm text-destructive">
          {error}
        </div>
      ) : (
        <StoreHistory entries={data ?? []} onChanged={reload} />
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
