"use client";

import { useState } from "react";
import { addStoreEntry, type StoreEntry } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  SkinSelector,
  type SelectedSkin,
} from "@/components/store/skin-selector";

export function ManualEntryForm({
  onAdded,
}: {
  onAdded: (entry: StoreEntry) => void;
}) {
  const [open, setOpen] = useState(false);
  const [skin, setSkin] = useState<SelectedSkin | null>(null);
  const [marketType, setMarketType] = useState<"daily" | "night_market">("daily");
  const [prices, setPrices] = useState({ original: "", discounted: "" });
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!skin) {
      setError("Select a skin from the catalogue first.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const entry = await addStoreEntry({
        skin_uuid: skin.skin_uuid,
        skin_name: skin.skin_name,
        weapon_name: skin.weapon_name,
        display_icon: skin.display_icon,
        content_tier: skin.content_tier,
        original_price: Number(prices.original),
        discounted_price: Number(prices.discounted),
        market_type: marketType,
        note: note.trim() || null,
      });
      onAdded(entry);
      setSkin(null);
      setPrices({ original: "", discounted: "" });
      setNote("");
      setOpen(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save entry");
    } finally {
      setBusy(false);
    }
  }

  if (!open) {
    return (
      <Button variant="outline" onClick={() => setOpen(true)}>
        + Add manual offer
      </Button>
    );
  }

  return (
    <form
      onSubmit={submit}
      className="grid gap-4 rounded-xl border bg-card p-5 sm:grid-cols-2"
    >
      <div className="flex flex-col gap-1.5 sm:col-span-2">
        <Label>Skin</Label>
        <SkinSelector value={skin} onSelect={setSkin} />
      </div>

      <div className="flex flex-col gap-1.5">
        <Label>Market</Label>
        <select
          value={marketType}
          onChange={(e) =>
            setMarketType(e.target.value as "daily" | "night_market")
          }
          className="h-9 rounded-md border border-input bg-background px-3 text-sm"
        >
          <option value="daily">Daily store</option>
          <option value="night_market">Night Market</option>
        </select>
      </div>
      <div className="flex flex-col gap-1.5">
        <Label htmlFor="me-note">Note (optional)</Label>
        <Input
          id="me-note"
          value={note}
          onChange={(e) => setNote(e.target.value)}
        />
      </div>
      <div className="flex flex-col gap-1.5">
        <Label htmlFor="me-orig">Original price (VP)</Label>
        <Input
          id="me-orig"
          type="number"
          min={0}
          required
          value={prices.original}
          onChange={(e) =>
            setPrices((p) => ({ ...p, original: e.target.value }))
          }
        />
      </div>
      <div className="flex flex-col gap-1.5">
        <Label htmlFor="me-disc">Discounted price (VP)</Label>
        <Input
          id="me-disc"
          type="number"
          min={0}
          required
          value={prices.discounted}
          onChange={(e) =>
            setPrices((p) => ({ ...p, discounted: e.target.value }))
          }
        />
      </div>
      {error && <p className="text-sm text-destructive sm:col-span-2">{error}</p>}
      <p className="text-xs text-muted-foreground sm:col-span-2">
        Offers expire at the next store rotation (daily reset or weekly Night
        Market reset, UTC). Limits: 4 daily · 6 Night Market per rotation.
      </p>
      <div className="flex gap-2 sm:col-span-2">
        <Button type="submit" disabled={busy || !skin}>
          {busy ? "Saving…" : "Save offer"}
        </Button>
        <Button type="button" variant="ghost" onClick={() => setOpen(false)}>
          Cancel
        </Button>
      </div>
    </form>
  );
}
