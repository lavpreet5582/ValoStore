"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  getValorantMatches,
  getValorantPlayer,
  type ValorantMatch,
  type ValorantPlayer,
} from "@/lib/api";

export function ValorantSearch() {
  const [riotId, setRiotId] = useState("");
  const [player, setPlayer] = useState<ValorantPlayer | null>(null);
  const [matches, setMatches] = useState<ValorantMatch[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setPlayer(null);
    setMatches([]);
    try {
      const [p, m] = await Promise.all([
        getValorantPlayer(riotId),
        getValorantMatches(riotId, 5),
      ]);
      setPlayer(p);
      setMatches(m.matches);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Lookup failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <form onSubmit={handleSearch} className="flex gap-2">
        <Input
          placeholder="Riot ID (name#tag)"
          value={riotId}
          onChange={(e) => setRiotId(e.target.value)}
          required
        />
        <Button type="submit" disabled={loading}>
          {loading ? "Searching…" : "Search"}
        </Button>
      </form>

      {error && <p className="text-sm text-destructive">{error}</p>}

      {player && (
        <div className="flex flex-col gap-3">
          <p className="font-semibold">
            {player.gameName}#{player.tagLine}
          </p>
          {matches.length === 0 ? (
            <p className="text-sm text-muted-foreground">No recent matches.</p>
          ) : (
            <ul className="flex flex-col gap-2">
              {matches.map((m) => (
                <li
                  key={m.matchId}
                  className="flex items-center justify-between rounded-md border px-3 py-2 text-sm"
                >
                  <span>
                    {m.mapId ?? "Unknown map"} · {m.gameMode ?? ""}
                  </span>
                  <span className={m.won ? "text-green-600" : "text-red-600"}>
                    {m.won ? "Victory" : "Defeat"}
                  </span>
                  <span className="text-muted-foreground">
                    {m.kills}/{m.deaths}/{m.assists}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
