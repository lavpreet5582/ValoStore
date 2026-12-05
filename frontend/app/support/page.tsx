import Link from "next/link";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

const faqs = [
  {
    q: "How do I place an order?",
    a: "Browse weapons and skins in the Valorant section, open a skin, pick a variant, and add it to your cart. Checkout requires a ValoStore account.",
  },
  {
    q: "What payment methods do you accept?",
    a: "We accept all major credit and debit cards, plus popular e-wallets. All payments are processed securely.",
  },
  {
    q: "How long does delivery take?",
    a: "Digital items are delivered to your account within minutes of purchase. If delivery is delayed beyond 24 hours, contact support with your order ID.",
  },
  {
    q: "Can I get a refund?",
    a: "Refunds are available for undelivered or incorrect orders. Once a digital item has been delivered to your account, refunds are generally not possible.",
  },
  {
    q: "Is my account safe?",
    a: "Yes. We never ask for your Riot password. Delivery is handled through official channels, and your credentials stay encrypted.",
  },
  {
    q: "Why do prices show VP?",
    a: "Prices shown are estimates based on the skin's content tier in Valorant Points. Final pricing may vary during store events.",
  },
];

export default function SupportPage() {
  return (
    <main className="mx-auto flex min-h-screen w-full max-w-3xl flex-col gap-8 px-6 py-16">
      <header className="flex flex-col gap-2">
        <h1 className="text-4xl font-bold">Support</h1>
        <p className="text-muted-foreground">
          Answers to common questions — can't find what you need?{" "}
          <Link href="/contact" className="text-primary underline-offset-4 hover:underline">
            Contact us
          </Link>
          .
        </p>
      </header>

      <div className="flex flex-col gap-4">
        {faqs.map((faq) => (
          <Card key={faq.q}>
            <CardHeader>
              <CardTitle className="text-base">{faq.q}</CardTitle>
              <CardDescription className="text-foreground">
                {faq.a}
              </CardDescription>
            </CardHeader>
          </Card>
        ))}
      </div>
    </main>
  );
}
