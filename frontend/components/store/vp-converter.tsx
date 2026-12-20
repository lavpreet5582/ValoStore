"use client";

import { useMemo, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import { getUserSettings, updateUserSettings, type VpPack } from "@/lib/api";
import { useAsyncData } from "@/lib/hooks";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";

const SYMBOLS: Record<string, string> = { INR: "₹", USD: "$", EUR: "€" };

interface PackEval {
  pack: VpPack;
  packsNeeded: number;
  totalCost: number;
  vpReceived: number;
  leftoverVp: number;
  inrPerVp: number;
  proportionalCost: number;
}

function evaluate(packs: VpPack[], vpNeeded: number): PackEval[] {
  return packs
    .filter((p) => p.vp_amount > 0 && p.inr_price > 0)
    .map((p) => {
      const packsNeeded = Math.max(1, Math.ceil(vpNeeded / p.vp_amount));
      const totalCost = packsNeeded * p.inr_price;
      const vpReceived = packsNeeded * p.vp_amount;
      return {
        pack: p,
        packsNeeded,
        totalCost,
        vpReceived,
        leftoverVp: vpReceived - vpNeeded,
        inrPerVp: p.inr_price / p.vp_amount,
        proportionalCost: vpNeeded * (p.inr_price / p.vp_amount),
      };
    })
    .sort((a, b) => a.totalCost - b.totalCost);
}

export function VPConverter() {
  const { data: settings, loading, reload } = useAsyncData(getUserSettings, []);
  const [packs, setPacks] = useState<VpPack[] | null>(null);
  const [vpNeeded, setVpNeeded] = useState(1775);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  const currentPacks = packs ?? settings?.vp_packs ?? [];
  const currency = settings?.currency ?? "INR";
  const symbol = SYMBOLS[currency] ?? `${currency} `;

  const results = useMemo(
    () => evaluate(currentPacks, vpNeeded),
    [currentPacks, vpNeeded]
  );
  const best = results[0];

  function updatePack(i: number, patch: Partial<VpPack>) {
    setPacks(
      currentPacks.map((p, idx) => (idx === i ? { ...p, ...patch } : p))
    );
    setSaved(false);
  }

  async function save() {
    setSaving(true);
    try {
      await updateUserSettings({ vp_packs: currentPacks });
      setSaved(true);
      reload();
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return (
      <div className="flex flex-col gap-3">
        <Skeleton className="h-40 w-full" />
        <Skeleton className="h-40 w-full" />
      </div>
    );
  }

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <section className="flex flex-col gap-4 rounded-xl border bg-card p-5">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold">VP pack pricing ({currency})</h3>
          <Button
            size="sm"
            variant="outline"
            onClick={() =>
              setPacks([...currentPacks, { vp_amount: 1000, inr_price: 0 }])
            }
          >
            <Plus className="h-4 w-4" /> Add pack
          </Button>
        </div>
        <p className="text-xs text-muted-foreground">
          Enter the VP amount and price for each pack you can actually buy in
          your region. Nothing is hardcoded.
        </p>

        {currentPacks.length === 0 && (
          <p className="text-sm text-muted-foreground">
            No packs configured yet — add your regional VP pack prices.
          </p>
        )}

        {currentPacks.map((p, i) => (
          <div key={i} className="flex items-end gap-2">
            <div className="flex-1">
              <Label className="text-xs">VP amount</Label>
              <Input
                type="number"
                min={1}
                value={p.vp_amount}
                onChange={(e) =>
                  updatePack(i, { vp_amount: Number(e.target.value) })
                }
              />
            </div>
            <div className="flex-1">
              <Label className="text-xs">Price ({currency})</Label>
              <Input
                type="number"
                min={0}
                step="0.01"
                value={p.inr_price}
                onChange={(e) =>
                  updatePack(i, { inr_price: Number(e.target.value) })
                }
              />
            </div>
            <Button
              size="icon"
              variant="ghost"
              aria-label="Remove pack"
              onClick={() =>
                setPacks(currentPacks.filter((_, idx) => idx !== i))
              }
            >
              <Trash2 className="h-4 w-4" />
            </Button>
          </div>
        ))}

        <div className="flex items-center gap-3">
          <Button onClick={save} disabled={saving || saved}>
            {saved ? "Saved" : saving ? "Saving…" : "Save packs"}
          </Button>
          {saved && (
            <span className="text-xs text-emerald-400">Saved to your account</span>
          )}
        </div>
      </section>

      <section className="flex flex-col gap-4 rounded-xl border bg-card p-5">
        <h3 className="font-semibold">VP → INR calculator</h3>
        <div className="flex flex-col gap-2">
          <Label htmlFor="vp-needed">VP you need</Label>
          <Input
            id="vp-needed"
            type="number"
            min={1}
            value={vpNeeded}
            onChange={(e) => setVpNeeded(Math.max(1, Number(e.target.value) || 1))}
            className="max-w-48"
          />
        </div>

        {results.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            Configure at least one VP pack to see calculations.
          </p>
        ) : (
          <>
            {best && (
              <div className="rounded-lg border border-primary/40 bg-primary/5 p-4 text-sm">
                <p className="font-semibold text-primary">Best option</p>
                <p>
                  Buy {best.packsNeeded}× {best.pack.vp_amount.toLocaleString()}{" "}
                  VP pack{best.packsNeeded > 1 ? "s" : ""} for{" "}
                  <span className="font-bold">
                    {symbol}
                    {best.totalCost.toLocaleString()}
                  </span>{" "}
                  → {best.vpReceived.toLocaleString()} VP
                </p>
                <p className="text-muted-foreground">
                  Proportional value:{" "}
                  {symbol}
                  {best.proportionalCost.toFixed(2)} · Leftover:{" "}
                  {best.leftoverVp.toLocaleString()} VP
                </p>
              </div>
            )}

            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b text-left text-xs text-muted-foreground">
                    <th className="py-2 pr-3">Pack</th>
                    <th className="py-2 pr-3">Packs</th>
                    <th className="py-2 pr-3">Total</th>
                    <th className="py-2 pr-3">VP received</th>
                    <th className="py-2 pr-3">Leftover VP</th>
                    <th className="py-2">{symbol}/VP</th>
                  </tr>
                </thead>
                <tbody>
                  {results.map((r, i) => (
                    <tr
                      key={i}
                      className={
                        i === 0 ? "border-b bg-primary/5 font-medium" : "border-b"
                      }
                    >
                      <td className="py-2 pr-3">
                        {r.pack.vp_amount.toLocaleString()} VP
                      </td>
                      <td className="py-2 pr-3">{r.packsNeeded}</td>
                      <td className="py-2 pr-3">
                        {symbol}
                        {r.totalCost.toLocaleString()}
                      </td>
                      <td className="py-2 pr-3">
                        {r.vpReceived.toLocaleString()}
                      </td>
                      <td className="py-2 pr-3">{r.leftoverVp.toLocaleString()}</td>
                      <td className="py-2">{r.inrPerVp.toFixed(2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="text-xs text-muted-foreground">
              Prices are whatever you configure — verify them against your
              region&apos;s official store before purchasing.
            </p>
          </>
        )}
      </section>
    </div>
  );
}
