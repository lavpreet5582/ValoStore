import { DetailSkeleton } from "@/components/skeletons";

export default function SkinLoading() {
  return (
    <main className="mx-auto flex min-h-screen w-full max-w-4xl flex-col gap-8 px-6 py-16">
      <div className="h-9 w-40 animate-pulse rounded bg-muted" />
      <DetailSkeleton />
    </main>
  );
}
