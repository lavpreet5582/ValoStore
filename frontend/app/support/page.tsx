export default function Page() {
  return <main className="mx-auto max-w-3xl space-y-8 px-6 py-14">
    <h1 className="text-4xl font-bold">Using ValoStore</h1>
    <section><h2 className="mb-2 text-xl font-semibold">Explore skins</h2><p className="leading-7 text-muted-foreground">Open the catalogue and choose a weapon to browse its skins. You can preview available variants without a Riot login.</p></section>
    <section><h2 className="mb-2 text-xl font-semibold">Record an offer</h2><p className="leading-7 text-muted-foreground">Sign in to ValoStore, open <a className="underline" href="/history">History</a> and choose Add manual offer. Select the market and skin, enter the VP values and save. You can record four daily offers or six Night Market offers per rotation.</p></section>
    <section><h2 className="mb-2 text-xl font-semibold">Check your wishlist</h2><p className="leading-7 text-muted-foreground">Save the skins you want, then check your recorded offers for matches. The app cannot fetch your shop from Riot. Notification settings save preferences only.</p></section>
    <section><h2 className="mb-2 text-xl font-semibold">Manage your account</h2><p className="leading-7 text-muted-foreground">Open <a className="underline" href="/settings">Settings</a> to manage preferences or delete your ValoStore account. For purchase or refund questions, visit <a className="underline" href="https://support-valorant.riotgames.com/">Riot Support</a>.</p></section>
  </main>;
}
