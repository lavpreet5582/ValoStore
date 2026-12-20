"use client";

import Link from "next/link";
import {
  getDailyStore,
  getWishlist,
  type StoreResponse,
} from "@/lib/api";
import { useAsyncData, useAuth } from "@/lib/hooks";
import { RequireAuth } from "@/components/store/require-auth";
import { ProviderStatus } from "@/components/store/provider-status";
import { CurrencyBalance } from "@/components/store/currency-balance";
import { StoreCountdown } from "@/components/store/store-countdown";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

const QUICK_LINKS = [
  { href: "/store", title: "Daily Store", desc: "Today's four offers" },
  { href: "/night-market", title: "Night Market", desc: "Six deep discounts" },
  { href: "/bundles", title: "Bundles", desc: "Featured bundle offers" },
  { href: "/wishlist", title: "Wishlist", desc: "Skins you're watching" },
  { href: "/history", title: "History", desc: "Recorded offers" },
  { href: "/settings", title: "Settings", desc: "VP packs & alerts" },
];

function Dashboard() {
  const { authenticated } = useAuth();

  const store = useAsyncData<StoreResponse | null>(
    () => (authenticated ? getDailyStore() : Promise.resolve(null)),
    [authenticated]
  );
  const wishlist = useAsyncData(
    () => (authenticated ? getWishlist() : Promise.resolve([])),
    [authenticated]
  );

  const offers = store.data?.offers ?? [];
  const wishlistItems = wishlist.data ?? [];
  const matched = wishlistItems.filter((i) => i.matched_in_entries).length;

  return (
    <main className="mx-auto flex w-full max-w-6xl flex-col gap-8 px-4 py-8 sm:px-6">
      <header className="flex flex-col gap-2">
        <h1 className="text-3xl font-bold">Dashboard</h1>
        <p className="text-muted-foreground">
          Your VALORANT store companion — offers, wishlist, and VP math in one
          place.
        </p>
      </header>

      <section className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Wallet</CardDescription>
            <CardTitle className="text-lg">
              <CurrencyBalance />
            </CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Wishlist</CardDescription>
            <CardTitle className="text-lg">
              {wishlist.loading ? (
                <Skeleton className="h-7 w-16" />
              ) : (
                `${wishlistItems.length} skins`
              )}
            </CardTitle>
            {!wishlist.loading && matched > 0 && (
              <p className="text-xs text-primary">
                {matched} match{matched === 1 ? "" : "es"} your recorded offers
              </p>
            )}
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardDescription>Store rotation</CardDescription>
            <CardTitle className="text-lg">
              {store.loading ? (
                <Skeleton className="h-7 w-24" />
              ) : offers[0] ? (
                <StoreCountdown expirationTime={offers[0].expiration_time} />
              ) : (
                "—"
              )}
            </CardTitle>
            {store.data && (
              <ProviderStatus
                provider={store.data.provider}
                isMock={store.data.is_mock_data}
              />
            )}
          </CardHeader>
        </Card>
      </section>

      <section>
        <h2 className="mb-4 text-xl font-semibold">Quick links</h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {QUICK_LINKS.map(({ href, title, desc }) => (
            <Link key={href} href={href} className="group">
              <Card className="h-full transition-colors group-hover:border-primary/50">
                <CardHeader>
                  <CardTitle className="text-base">{title}</CardTitle>
                  <CardDescription>{desc}</CardDescription>
                </CardHeader>
                <CardContent>
                  <Button variant="outline" size="sm">
                    Open
                  </Button>
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      </section>
    </main>
  );
}

export default function DashboardPage() {
  return (
    <RequireAuth>
      <Dashboard />
    </RequireAuth>
  );
}
