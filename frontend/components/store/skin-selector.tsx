"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Search, X } from "lucide-react";
import { getValorantWeapons } from "@/lib/api";
import { useAsyncData } from "@/lib/hooks";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";

export interface SelectedSkin {
  skin_uuid: string;
  skin_name: string | null;
  weapon_name: string | null;
  display_icon: string | null;
  content_tier: string | null;
}

interface FlatSkin extends SelectedSkin {
  key: string;
}

export function SkinSelector({
  value,
  onSelect,
}: {
  value: SelectedSkin | null;
  onSelect: (skin: SelectedSkin | null) => void;
}) {
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const boxRef = useRef<HTMLDivElement>(null);

  const { data: weapons, loading } = useAsyncData(getValorantWeapons, []);

  const skins = useMemo<FlatSkin[]>(() => {
    const out: FlatSkin[] = [];
    for (const w of weapons ?? []) {
      for (const s of w.skins ?? []) {
        out.push({
          key: s.uuid,
          skin_uuid: s.uuid,
          skin_name: s.displayName,
          weapon_name: w.displayName,
          display_icon: s.displayIcon,
          content_tier:
            s.contentTier?.devName ?? s.contentTier?.displayName ?? null,
        });
      }
    }
    return out;
  }, [weapons]);

  const results = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return [];
    return skins
      .filter(
        (s) =>
          (s.skin_name ?? "").toLowerCase().includes(q) ||
          (s.weapon_name ?? "").toLowerCase().includes(q)
      )
      .slice(0, 8);
  }, [skins, query]);

  useEffect(() => {
    function onClick(e: MouseEvent) {
      if (boxRef.current && !boxRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, []);

  if (value) {
    return (
      <div className="flex items-center gap-3 rounded-lg border bg-secondary/40 p-3">
        {value.display_icon ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={value.display_icon}
            alt={value.skin_name ?? "Skin"}
            className="h-12 w-12 object-contain"
          />
        ) : (
          <div className="h-12 w-12 rounded bg-secondary" />
        )}
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-medium">{value.skin_name}</p>
          <p className="truncate text-xs text-muted-foreground">
            {value.weapon_name}
            {value.content_tier ? ` · ${value.content_tier}` : ""}
          </p>
        </div>
        <button
          type="button"
          aria-label="Clear selection"
          onClick={() => onSelect(null)}
          className="rounded-md p-1 text-muted-foreground hover:bg-accent"
        >
          <X className="h-4 w-4" />
        </button>
      </div>
    );
  }

  return (
    <div ref={boxRef} className="relative">
      <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
      <Input
        placeholder={loading ? "Loading catalogue…" : "Search skins or weapons…"}
        value={query}
        onChange={(e) => {
          setQuery(e.target.value);
          setOpen(true);
        }}
        onFocus={() => setOpen(true)}
        className="pl-9"
        autoComplete="off"
      />
      {open && query.trim() && (
        <div className="absolute z-20 mt-1 max-h-72 w-full overflow-y-auto rounded-lg border bg-popover shadow-lg">
          {loading ? (
            <div className="flex flex-col gap-2 p-3">
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-full" />
            </div>
          ) : results.length === 0 ? (
            <p className="p-3 text-sm text-muted-foreground">
              No skins match “{query}”.
            </p>
          ) : (
            results.map((s) => (
              <button
                key={s.key}
                type="button"
                onClick={() => {
                  onSelect({
                    skin_uuid: s.skin_uuid,
                    skin_name: s.skin_name,
                    weapon_name: s.weapon_name,
                    display_icon: s.display_icon,
                    content_tier: s.content_tier,
                  });
                  setQuery("");
                  setOpen(false);
                }}
                className={cn(
                  "flex w-full items-center gap-3 px-3 py-2 text-left hover:bg-accent"
                )}
              >
                {s.display_icon ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={s.display_icon}
                    alt=""
                    className="h-9 w-9 shrink-0 object-contain"
                  />
                ) : (
                  <div className="h-9 w-9 shrink-0 rounded bg-secondary" />
                )}
                <span className="min-w-0">
                  <span className="block truncate text-sm font-medium">
                    {s.skin_name}
                  </span>
                  <span className="block truncate text-xs text-muted-foreground">
                    {s.weapon_name}
                  </span>
                </span>
              </button>
            ))
          )}
        </div>
      )}
    </div>
  );
}
