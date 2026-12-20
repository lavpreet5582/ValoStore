"use client";

import { useState } from "react";
import { Trash2 } from "lucide-react";
import { deleteStoreEntry, type StoreEntry } from "@/lib/api";
import { Button } from "@/components/ui/button";

export function StoreHistory({
  entries,
  onChanged,
}: {
  entries: StoreEntry[];
  onChanged: () => void;
}) {
  const [busyId, setBusyId] = useState<string | null>(null);

  async function remove(id: string) {
    setBusyId(id);
    try {
      await deleteStoreEntry(id);
      onChanged();
    } finally {
      setBusyId(null);
    }
  }

  if (entries.length === 0) {
    return (
      <div className="rounded-xl border border-dashed p-10 text-center text-muted-foreground">
        No recorded offers yet. Add a manual offer below or save offers you
        find in the store.
      </div>
    );
  }

  return (
    <ul className="flex flex-col gap-3">
      {entries.map((e) => (
        <li
          key={e.id}
          className="flex items-center gap-4 rounded-xl border bg-card p-4"
        >
          {e.display_icon ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src={e.display_icon}
              alt={e.skin_name ?? "Skin"}
              className="h-14 w-14 shrink-0 object-contain"
            />
          ) : (
            <div className="h-14 w-14 shrink-0 rounded-lg bg-secondary" />
          )}
          <div className="min-w-0 flex-1">
            <p className="truncate font-medium">
              {e.skin_name ?? e.skin_uuid}
              {e.weapon_name && (
                <span className="text-muted-foreground"> · {e.weapon_name}</span>
              )}
            </p>
            <p className="text-sm text-muted-foreground">
              {e.discounted_price.toLocaleString()} {e.currency} (was{" "}
              {e.original_price.toLocaleString()}) · -{e.discount_percentage}%
            </p>
            {e.note && <p className="text-xs text-muted-foreground">{e.note}</p>}
            <p className="text-xs text-muted-foreground">
              {e.source} · added {new Date(e.created_at).toLocaleDateString()}
            </p>
          </div>
          <Button
            size="icon"
            variant="ghost"
            aria-label="Delete entry"
            disabled={busyId === e.id}
            onClick={() => remove(e.id)}
          >
            <Trash2 className="h-4 w-4" />
          </Button>
        </li>
      ))}
    </ul>
  );
}
