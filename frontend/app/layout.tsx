import type { Metadata, Viewport } from "next";
import { PwaRegister } from "@/components/pwa-register";
import { SiteHeader } from "@/components/site-header";
import { SiteFooter } from "@/components/site-footer";
import { AppSidebar } from "@/components/app-sidebar";
import { MobileNav } from "@/components/mobile-nav";
import "./globals.css";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "ValoStore",
  description: "VALORANT personal store companion",
};

export const viewport: Viewport = {
  themeColor: "#0F1923",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  if (process.env.CATALOG_ONLY === "1") {
    return (
      <html lang="en" className="dark">
        <body>
          <header className="border-b p-5 text-center">
            <a className="font-bold" href="/valorant">ValoStore · Catalogue preview</a>
            <p className="text-sm text-muted-foreground">Accounts and personal offers are disabled for this preview.</p>
          </header>
          {children}
          <SiteFooter />
        </body>
      </html>
    );
  }
  return (
    <html lang="en" className="dark" suppressHydrationWarning>
      <body suppressHydrationWarning>
        <SiteHeader />
        <div className="flex">
          <AppSidebar />
          <div className="min-w-0 flex-1 pb-16 lg:pb-0">{children}</div>
        </div>
        <SiteFooter />
        <MobileNav />
        <PwaRegister />
      </body>
    </html>
  );
}
