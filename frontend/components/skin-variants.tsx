"use client";

import { useState } from "react";

interface Chroma {
  uuid: string;
  displayName: string | null;
  swatch: string | null;
  fullRender: string | null;
  streamedVideo: string | null;
}

export function SkinVariants({ chromas }: { chromas: Chroma[] }) {
  const [selectedUuid, setSelectedUuid] = useState(chromas[0]?.uuid);
  const selected = chromas.find((c) => c.uuid === selectedUuid) ?? chromas[0];

  if (!selected) return null;

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap gap-1.5">
        {chromas.map((chroma) => {
          const isSelected = chroma.uuid === selected.uuid;
          const img = chroma.swatch ?? chroma.fullRender;
          return (
            <button
              key={chroma.uuid}
              type="button"
              title={chroma.displayName ?? "Variant"}
              onClick={() => setSelectedUuid(chroma.uuid)}
              className={`flex h-9 w-9 items-center justify-center rounded border p-1 transition-colors sm:h-10 sm:w-10 ${
                isSelected
                  ? "border-primary bg-accent ring-1 ring-primary"
                  : "hover:bg-accent"
              }`}
            >
              {img && (
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  src={img}
                  alt={chroma.displayName ?? "Variant"}
                  className="h-full w-full object-contain"
                />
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
        ) : selected.fullRender ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={selected.fullRender}
            alt={selected.displayName ?? "Chroma"}
            className="aspect-video w-full object-contain"
          />
        ) : (
          <p className="p-6 text-center text-sm text-muted-foreground">
            No preview available for this variant.
          </p>
        )}
      </div>
      <p className="text-center text-sm font-medium">{selected.displayName}</p>
    </div>
  );
}
