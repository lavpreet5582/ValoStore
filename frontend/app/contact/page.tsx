export default function Page() {
  return <main className="mx-auto max-w-3xl space-y-8 px-6 py-14">
    <h1 className="text-4xl font-bold">Contact ValoStore</h1>
    <section><h2 className="mb-2 text-xl font-semibold">Report a technical issue</h2><p className="leading-7 text-muted-foreground">Use <a className="underline" href="https://github.com/lavpreet5582/ValoStore/issues/new">GitHub Issues</a> for public bug reports. Include the affected page, device and steps. Leave out your email, passwords, tokens and screenshots containing personal information.</p></section>
    <section><h2 className="mb-2 text-xl font-semibold">Account and privacy</h2><p className="leading-7 text-muted-foreground">You can delete your account in Settings. Never share a password or sign-in code. For questions about Riot purchases, contact Riot Support directly.</p></section>
    {process.env.SUPPORT_EMAIL && <a className="block underline" href={"mailto:" + process.env.SUPPORT_EMAIL}>Email support privately</a>}
  </main>;
}
