"use client";

export function ProviderStatus({
  provider,
  isMock,
}: {
  provider: string;
  isMock: boolean;
}) {
  return (
    <div className="flex items-center gap-2 text-xs">
      <span
        className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 ${
          isMock
            ? "border-amber-400/40 bg-amber-400/10 text-amber-300"
            : "border-emerald-400/40 bg-emerald-400/10 text-emerald-300"
        }`}
      >
        <span
          className={`h-1.5 w-1.5 rounded-full ${
            isMock ? "bg-amber-400" : "bg-emerald-400"
          }`}
        />
        {provider}
      </span>
      {provider === "manual" && <span>Offers you enter in History. No automatic Riot sync.</span>}
      {isMock && (
        <span className="text-muted-foreground">
          Sample data — not your real store
        </span>
      )}
    </div>
  );
}
