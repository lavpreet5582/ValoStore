import { CardGridSkeleton } from "@/components/skeletons";

export default function ValorantLoading() {
  return (
    <main className="mx-auto flex min-h-screen w-full max-w-6xl flex-col gap-10 px-6 py-16">
      <div className="flex flex-col gap-2">
        <div className="h-10 w-48 animate-pulse rounded bg-muted" />
        <div className="h-5 w-72 animate-pulse rounded bg-muted" />
      </div>
      <div className="flex flex-col gap-4">
        <div className="h-8 w-40 animate-pulse rounded bg-muted" />
        <div className="h-10 max-w-sm animate-pulse rounded bg-muted" />
      </div>
      <div className="flex flex-col gap-4">
        <div className="h-8 w-32 animate-pulse rounded bg-muted" />
        <CardGridSkeleton />
      </div>
    </main>
  );
}
