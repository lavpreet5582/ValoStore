import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function ContactPage() {
  return (
    <main className="mx-auto flex min-h-screen w-full max-w-3xl flex-col gap-8 px-6 py-16">
      <header className="flex flex-col gap-2">
        <h1 className="text-4xl font-bold">Contact us</h1>
        <p className="text-muted-foreground">
          Get in touch with the ValoStore team.
        </p>
      </header>

      <div className="grid gap-4 sm:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Email</CardTitle>
          </CardHeader>
          <CardContent>
            <a
              href="mailto:support@valostore.gg"
              className="text-primary underline-offset-4 hover:underline"
            >
              support@valostore.gg
            </a>
            <p className="mt-2 text-sm text-muted-foreground">
              We usually reply within 24–48 hours.
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Discord</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Join our community server for announcements, drops, and quick
              questions.
            </p>
            <p className="mt-2 text-sm font-medium">discord.gg/valostore</p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Before you write</CardTitle>
        </CardHeader>
        <CardContent className="text-sm text-muted-foreground">
          <p>
            For order issues, account problems, or refunds, check the{" "}
            <a href="/support" className="text-primary underline-offset-4 hover:underline">
              Support page
            </a>{" "}
            first — most questions are answered there.
          </p>
        </CardContent>
      </Card>
    </main>
  );
}
