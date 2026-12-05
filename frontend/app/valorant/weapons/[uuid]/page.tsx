import Link from "next/link";
import { notFound } from "next/navigation";
import { getValorantWeapons } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { SkinBrowser } from "@/components/skin-browser";

export default async function WeaponSkinsPage({
  params,
}: {
  params: Promise<{ uuid: string }>;
}) {
  const { uuid } = await params;

  const weapons = await getValorantWeapons().catch(() => []);
  const weapon = weapons.find((w) => w.uuid === uuid);
  if (!weapon) notFound();

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-6xl flex-col gap-8 px-6 py-16">
      <Button asChild variant="outline" className="w-fit">
        <Link href="/valorant">← All weapons</Link>
      </Button>

      <header className="flex items-center gap-4">
        {weapon.displayIcon && (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={weapon.displayIcon}
            alt={weapon.displayName ?? "Weapon"}
            className="h-16 w-16 object-contain"
          />
        )}
        <div>
          <h1 className="text-3xl font-bold">{weapon.displayName}</h1>
          <p className="text-muted-foreground">
            {weapon.skins.length} skins
          </p>
        </div>
      </header>

      <SkinBrowser skins={weapon.skins} />
    </main>
  );
}
