import { Skeleton } from "@/components/ui/skeleton";

export function CardGridSkeleton({ count = 12 }: { count?: number }) {
  return (
    <div className="grid grid-cols-2 gap-4 sm:grid-cols-4 lg:grid-cols-6">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="flex flex-col items-center gap-2 rounded-lg border p-4">
          <Skeleton className="h-16 w-16 rounded" />
          <Skeleton className="h-3 w-20" />
          <Skeleton className="h-2.5 w-12" />
        </div>
      ))}
    </div>
  );
}

export function DetailSkeleton() {
  return (
    <div className="flex flex-col items-center gap-4">
      <Skeleton className="h-48 w-48 rounded-lg" />
      <Skeleton className="h-8 w-64" />
      <Skeleton className="h-5 w-40" />
      <Skeleton className="h-64 w-full rounded-lg" />
      <div className="flex w-full flex-wrap gap-1.5">
        {Array.from({ length: 8 }).map((_, i) => (
          <Skeleton key={i} className="h-10 w-10 rounded" />
        ))}
      </div>
      <Skeleton className="aspect-video w-full rounded-lg" />
    </div>
  );
}
