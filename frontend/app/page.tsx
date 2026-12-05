import { Suspense } from "react";
import { getItems } from "@/lib/api";
import { Button } from "@/components/ui/button";

async function ItemsGrid() {
  const items = await getItems().catch(() => []);

  if (items.length === 0) {
    return (
      <p className="text-muted-foreground">
        No items yet — add some to the items collection in MongoDB.
      </p>
    );
  }

  return (
    <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {items.map((item) => (
        <div
          key={item.id}
          className="flex flex-col gap-2 rounded-lg border p-4"
        >
          <h2 className="font-semibold">{item.name}</h2>
          <p className="text-muted-foreground">
            {typeof item.price === "number" ? `$${item.price.toFixed(2)}` : ""}
          </p>
          <Button className="mt-auto" size="sm">
            Add to cart
          </Button>
        </div>
      ))}
    </section>
  );
}

function ItemsSkeleton() {
  return (
    <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {Array.from({ length: 6 }).map((_, i) => (
        <div key={i} className="h-32 animate-pulse rounded-lg border" />
      ))}
    </section>
  );
}

export default function Home() {
  return (
    <main className="mx-auto flex min-h-screen w-full max-w-6xl flex-col gap-8 px-6 py-16">
      <header className="flex flex-col gap-2">
        <h1 className="text-4xl font-bold">ValoStore</h1>
        <p className="text-muted-foreground">Welcome to the storefront.</p>
      </header>

      <Suspense fallback={<ItemsSkeleton />}>
        <ItemsGrid />
      </Suspense>
    </main>
  );
}
