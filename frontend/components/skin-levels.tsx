"use client";

import { useState } from "react";

interface Level {
  uuid: string;
  displayName: string | null;
  displayIcon: string | null;
  streamedVideo: string | null;
}

export function SkinLevels({ levels }: { levels: Level[] }) {
  const [selectedUuid, setSelectedUuid] = useState(levels[0]?.uuid);
  const selected = levels.find((l) => l.uuid === selectedUuid) ?? levels[0];

  if (!selected) return null;

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap gap-1.5">
        {levels.map((level, i) => {
          const isSelected = level.uuid === selected.uuid;
          return (
            <button
              key={level.uuid}
              type="button"
              title={level.displayName ?? `Level ${i + 1}`}
              onClick={() => setSelectedUuid(level.uuid)}
              className={`flex h-9 w-9 items-center justify-center rounded border p-1 transition-colors sm:h-10 sm:w-10 ${
                isSelected
                  ? "border-primary bg-accent ring-1 ring-primary"
                  : "hover:bg-accent"
              }`}
            >
              {level.displayIcon ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  src={level.displayIcon}
                  alt={level.displayName ?? `Level ${i + 1}`}
                  className="h-full w-full object-contain"
                />
              ) : (
                <span className="text-xs font-semibold text-muted-foreground">
                  {i + 1}
                </span>
              )}
            </button>
          );
        })}
      </div>

      <div className="overflow-hidden rounded-lg border bg-black">
        {selected.streamedVideo ? (
          <video
            key={selected.uuid}
            src={selected.streamedVideo}
            autoPlay
            loop
            muted
            playsInline
            controls
            className="aspect-video w-full object-contain"
          />
        ) : selected.displayIcon ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={selected.displayIcon}
            alt={selected.displayName ?? "Level"}
            className="aspect-video w-full object-contain"
          />
        ) : (
          <p className="p-6 text-center text-sm text-muted-foreground">
            No preview available for this level.
          </p>
        )}
      </div>
      <p className="text-center text-sm font-medium">
        {selected.displayName ?? "Level"}
      </p>
    </div>
  );
}
