import Link from "next/link";
import { notFound } from "next/navigation";
import { getValorantSkin, getValorantWeapons } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { SkinVariants } from "@/components/skin-variants";
import { SkinLevels } from "@/components/skin-levels";

export default async function SkinDetailPage({
  params,
}: {
  params: Promise<{ uuid: string }>;
}) {
  const { uuid } = await params;
  const [skin, weapons] = await Promise.all([
    getValorantSkin(uuid).catch(() => null),
    getValorantWeapons().catch(() => []),
  ]);
  if (!skin) notFound();

  const parentWeapon = weapons.find((w) =>
    w.skins.some((s) => s.uuid === uuid)
  );
  const backHref = parentWeapon
    ? `/valorant/weapons/${parentWeapon.uuid}`
    : "/valorant";
  const backLabel = parentWeapon
    ? `${parentWeapon.displayName} skins`
    : "All weapons";

  const tier = skin.contentTier;
  const price = tier?.estimatedPriceVp;

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-4xl flex-col gap-8 px-6 py-16">
      <Button asChild variant="outline" className="w-fit">
        <Link href={backHref}>← {backLabel}</Link>
      </Button>

      <header className="flex flex-col items-center gap-4 text-center">
        {skin.displayIcon && (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={skin.displayIcon}
            alt={skin.displayName ?? "Skin"}
            className="h-48 w-48 object-contain"
          />
        )}
        <h1 className="text-3xl font-bold">{skin.displayName}</h1>
        <div className="flex items-center gap-3">
          {tier && (
            <span className="flex items-center gap-1.5 rounded-full border px-3 py-1 text-sm">
              {tier.displayIcon && (
                // eslint-disable-next-line @next/next/no-img-element
                <img src={tier.displayIcon} alt="" className="h-4 w-4" />
              )}
              {tier.displayName}
            </span>
          )}
          {price != null && (
            <span className="rounded-full bg-primary px-3 py-1 text-sm font-semibold text-primary-foreground">
              {price.toLocaleString()} VP
            </span>
          )}
        </div>
        {price != null && (
          <p className="text-xs text-muted-foreground">
            Estimated store price based on {tier?.devName} tier
          </p>
        )}
      </header>

      {skin.wallpaper && (
        <div
          className="h-64 rounded-lg bg-cover bg-center"
          style={{ backgroundImage: `url(${skin.wallpaper})` }}
        />
      )}

      {skin.chromas.length > 0 && (
        <section className="flex flex-col gap-4">
          <h2 className="text-2xl font-semibold">
            Variants ({skin.chromas.length})
          </h2>
          <SkinVariants chromas={skin.chromas} />
        </section>
      )}

      {skin.levels.length > 0 && (
        <section className="flex flex-col gap-4">
          <h2 className="text-2xl font-semibold">
            Upgrade levels ({skin.levels.length})
          </h2>
          <SkinLevels levels={skin.levels} />
        </section>
      )}
    </main>
  );
}
