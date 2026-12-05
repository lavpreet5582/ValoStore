"use client";

import { useState } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import type { ValorantSkin } from "@/lib/api";

const PAGE_SIZE = 24;

export function SkinBrowser({ skins }: { skins: ValorantSkin[] }) {
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);

  const filtered = skins.filter((s) =>
    s.displayName?.toLowerCase().includes(query.toLowerCase())
  );
  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const currentPage = Math.min(page, totalPages);
  const pageSkins = filtered.slice(
    (currentPage - 1) * PAGE_SIZE,
    currentPage * PAGE_SIZE
  );

  return (
    <div className="flex flex-col gap-4">
      <Input
        placeholder="Search skins…"
        value={query}
        onChange={(e) => {
          setQuery(e.target.value);
          setPage(1);
        }}
        className="max-w-sm"
      />

      {pageSkins.length === 0 ? (
        <p className="text-muted-foreground">No skins match your search.</p>
      ) : (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4 lg:grid-cols-6">
          {pageSkins.map((skin) => (
            <Link
              key={skin.uuid}
              href={`/valorant/skins/${skin.uuid}`}
              className="flex flex-col items-center gap-2 rounded-lg border p-3 text-center transition-colors hover:bg-accent"
            >
              {skin.displayIcon && (
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  src={skin.displayIcon}
                  alt={skin.displayName ?? "Skin"}
                  className="h-16 w-16 object-contain"
                />
              )}
              <span className="text-xs font-medium">{skin.displayName}</span>
              {skin.contentTier?.estimatedPriceVp != null && (
                <span className="text-[10px] text-muted-foreground">
                  {skin.contentTier.estimatedPriceVp.toLocaleString()} VP
                </span>
              )}
            </Link>
          ))}
        </div>
      )}

      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-2">
          <Button
            variant="outline"
            size="sm"
            disabled={currentPage <= 1}
            onClick={() => setPage(currentPage - 1)}
          >
            ← Prev
          </Button>
          <span className="text-sm text-muted-foreground">
            Page {currentPage} of {totalPages}
          </span>
          <Button
            variant="outline"
            size="sm"
            disabled={currentPage >= totalPages}
            onClick={() => setPage(currentPage + 1)}
          >
            Next →
          </Button>
        </div>
      )}
    </div>
  );
}
