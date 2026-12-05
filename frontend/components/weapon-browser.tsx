"use client";

import { useState } from "react";
import Link from "next/link";
import { Input } from "@/components/ui/input";
import type { ValorantWeapon } from "@/lib/api";

export function WeaponBrowser({ weapons }: { weapons: ValorantWeapon[] }) {
  const [query, setQuery] = useState("");

  const filtered = weapons.filter((w) =>
    w.displayName?.toLowerCase().includes(query.toLowerCase())
  );

  return (
    <div className="flex flex-col gap-4">
      <Input
        placeholder="Search weapons…"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        className="max-w-sm"
      />
      {filtered.length === 0 ? (
        <p className="text-muted-foreground">No weapons match your search.</p>
      ) : (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4 lg:grid-cols-6">
          {filtered.map((weapon) => (
            <Link
              key={weapon.uuid}
              href={`/valorant/weapons/${weapon.uuid}`}
              className="flex flex-col items-center gap-2 rounded-lg border p-4 text-center transition-colors hover:bg-accent"
            >
              {weapon.displayIcon && (
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  src={weapon.displayIcon}
                  alt={weapon.displayName ?? "Weapon"}
                  className="h-16 w-16 object-contain"
                />
              )}
              <span className="text-sm font-semibold">
                {weapon.displayName}
              </span>
              <span className="text-xs text-muted-foreground">
                {weapon.skins.length} skins
              </span>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
