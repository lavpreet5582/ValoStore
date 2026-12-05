import { CardGridSkeleton } from "@/components/skeletons";

export default function WeaponLoading() {
  return (
    <main className="mx-auto flex min-h-screen w-full max-w-6xl flex-col gap-8 px-6 py-16">
      <div className="h-9 w-32 animate-pulse rounded bg-muted" />
      <div className="flex items-center gap-4">
        <div className="h-16 w-16 animate-pulse rounded bg-muted" />
        <div className="flex flex-col gap-2">
          <div className="h-8 w-40 animate-pulse rounded bg-muted" />
          <div className="h-4 w-24 animate-pulse rounded bg-muted" />
        </div>
      </div>
      <div className="h-10 max-w-sm animate-pulse rounded bg-muted" />
      <CardGridSkeleton />
    </main>
  );
}
