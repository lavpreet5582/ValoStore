import Link from "next/link";
import { getValorantWeapons } from "@/lib/api";
import { WeaponBrowser } from "@/components/weapon-browser";

export default async function ValorantPage() {
  const weapons = await getValorantWeapons().catch(() => []);

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-6xl flex-col gap-10 px-6 py-16">
      <header className="flex flex-col gap-2">
        <h1 className="text-4xl font-bold">Valorant</h1>
        <p className="text-muted-foreground">
          Browse weapons and skins — catalogue from Valorant-API.com.
        </p>
      </header>

      <section className="flex flex-col gap-4">
        <h2 className="text-2xl font-semibold">Weapons</h2>
        {weapons.length === 0 ? (
          <p className="text-muted-foreground">
            No weapons available — check that the backend is running.
          </p>
        ) : (
          <WeaponBrowser weapons={weapons} />
        )}
      </section>
    </main>
  );
}
