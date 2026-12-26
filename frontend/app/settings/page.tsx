"use client";
import { DeleteAccount } from "@/components/delete-account";

import { useEffect, useState } from "react";
import {
  getDailyStore,
  getNotificationPreferences,
  updateNotificationPreferences,
  type NotificationPreferences,
  type StoreResponse,
} from "@/lib/api";
import { useAsyncData, useAuth } from "@/lib/hooks";
import { RequireAuth } from "@/components/store/require-auth";
import { ProviderStatus } from "@/components/store/provider-status";
import { VPConverter } from "@/components/store/vp-converter";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";

const PREF_LABELS: {
  key: keyof Omit<NotificationPreferences, "updated_at">;
  label: string;
  desc: string;
}[] = [
  { key: "wishlist_alerts", label: "Wishlist alerts", desc: "Notify when a wishlisted skin appears in offers" },
  { key: "store_refresh", label: "Store refresh", desc: "Notify when the daily store rotates" },
  { key: "night_market", label: "Night Market", desc: "Notify when Night Market offers are available" },
  { key: "bundles", label: "Bundles", desc: "Notify about featured bundle offers" },
];

function NotificationPrefs() {
  const { authenticated } = useAuth();
  const { data, loading, reload } = useAsyncData<NotificationPreferences | null>(
    () => (authenticated ? getNotificationPreferences() : Promise.resolve(null)),
    [authenticated]
  );
  const [draft, setDraft] = useState<NotificationPreferences | null>(null);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (data) setDraft(data);
  }, [data]);

  async function save() {
    if (!draft) return;
    setSaving(true);
    try {
      const updated = await updateNotificationPreferences({
        wishlist_alerts: draft.wishlist_alerts,
        store_refresh: draft.store_refresh,
        night_market: draft.night_market,
        bundles: draft.bundles,
      });
      setDraft(updated);
      setSaved(true);
      reload();
      setTimeout(() => setSaved(false), 2000);
    } finally {
      setSaving(false);
    }
  }

  if (loading || !draft) return <Skeleton className="h-48 w-full" />;

  return (
    <section className="flex flex-col gap-4 rounded-xl border bg-card p-5">
      <div>
        <h3 className="font-semibold">Notification preferences</h3>
        <p className="text-xs text-muted-foreground">
          Stored on your account. Delivery channels are wired up once a
          notification backend is configured.
        </p>
      </div>
      {PREF_LABELS.map(({ key, label, desc }) => (
        <label
          key={key}
          className="flex cursor-pointer items-center justify-between gap-4"
        >
          <span>
            <span className="block text-sm font-medium">{label}</span>
            <span className="block text-xs text-muted-foreground">{desc}</span>
          </span>
          <input
            type="checkbox"
            className="h-5 w-5 accent-[#FF4655]"
            checked={draft[key]}
            onChange={(e) => {
              setDraft({ ...draft, [key]: e.target.checked });
              setSaved(false);
            }}
          />
        </label>
      ))}
      <div>
        <Button onClick={save} disabled={saving} size="sm">
          {saving ? "Saving…" : "Save preferences"}
        </Button>
        {saved && (
          <span className="ml-3 text-xs text-emerald-400">Saved</span>
        )}
      </div>
    </section>
  );
}

function Settings() {
  const { authenticated } = useAuth();
  const store = useAsyncData<StoreResponse | null>(
    () => (authenticated ? getDailyStore() : Promise.resolve(null)),
    [authenticated]
  );

  return (
    <main className="mx-auto flex w-full max-w-5xl flex-col gap-8 px-4 py-8 sm:px-6">
      <header className="flex flex-col gap-2">
        <h1 className="text-3xl font-bold">Settings</h1>
        <p className="text-muted-foreground">
          Provider status, notification preferences, and VP pricing.
        </p>
      </header>

      <section className="flex flex-col gap-3 rounded-xl border bg-card p-5">
        <h3 className="font-semibold">Data provider</h3>
        {store.data ? (
          <ProviderStatus
            provider={store.data.provider}
            isMock={store.data.is_mock_data}
          />
        ) : (
          <Skeleton className="h-6 w-48" />
        )}
        <p className="text-xs text-muted-foreground">
          The active provider is configured server-side via STORE_PROVIDER.
        </p>
      </section>

      <NotificationPrefs />

      <section className="flex flex-col gap-3">
        <div>
          <h2 className="text-xl font-semibold">VP → INR calculator</h2>
          <p className="text-sm text-muted-foreground">
            Configure your regional VP pack prices, then convert skin prices to
            real-world cost.
          </p>
        </div>
        <VPConverter />
      </section>
      <DeleteAccount />
    </main>
  );
}

export default function SettingsPage() {
  return (
    <RequireAuth>
      <Settings />
    </RequireAuth>
  );
}
