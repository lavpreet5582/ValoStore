import Link from "next/link";

export function SiteFooter() {
  return (
    <footer className="mt-auto border-t">
      <div className="mx-auto flex w-full max-w-6xl flex-col items-center justify-between gap-4 px-6 py-8 sm:flex-row">
        <p className="text-sm text-muted-foreground" suppressHydrationWarning>
          ValoStore is an independent fan project. Riot Games does not endorse it. VALORANT belongs to Riot Games. We do not sell skins or process purchases.
        </p>
        <nav className="flex flex-wrap gap-4 text-sm text-muted-foreground">
          <Link href="/" className="hover:text-foreground">Store</Link>
          <Link href="/valorant" className="hover:text-foreground">Valorant</Link>
          <Link href="/support" className="hover:text-foreground">Support</Link>
          <Link href="/contact" className="hover:text-foreground">Contact</Link>
          <Link href="/privacy">Privacy</Link><Link href="/terms">Terms</Link>
        </nav>
      </div>
    </footer>
  );
}
