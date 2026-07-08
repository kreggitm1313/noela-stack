import { TelegramAuth } from "@/components/TelegramAuth";
import { WalletConnect } from "@/components/WalletConnect";
import { EnterArena } from "@/components/EnterArena";
import { AICompanionChat } from "@/components/AICompanionChat";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Crosshair, Shield, Zap, Bot } from "lucide-react";

export default function HomePage() {
  return (
    <main className="mx-auto flex min-h-dvh max-w-lg flex-col gap-6 px-4 py-8">
      <header className="space-y-2 text-center">
        <p className="text-xs font-medium uppercase tracking-[0.2em] text-cyan-400/80">
          Base · Telegram Mini App
        </p>
        <h1 className="bg-gradient-to-r from-cyan-300 via-white to-purple-400 bg-clip-text text-4xl font-bold tracking-tight text-transparent">
          NOELA Arena
        </h1>
        <p className="text-sm text-muted-foreground">
          Shrinking zone · AI bots · gasless claim · Grok companion
        </p>
      </header>

      <Card className="border-border/80 bg-card/70 backdrop-blur">
        <CardHeader className="pb-2">
          <CardTitle className="text-base">1. Login</CardTitle>
          <CardDescription>
            Telegram → smart wallet (Account Abstraction, gasless)
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <TelegramAuth />
          <WalletConnect />
        </CardContent>
      </Card>

      <Card className="border-border/80 bg-card/70 backdrop-blur">
        <CardHeader className="pb-2">
          <CardTitle className="text-base">2. Enter Arena</CardTitle>
          <CardDescription>On-chain entry stamp, then drop into Phaser</CardDescription>
        </CardHeader>
        <CardContent>
          <EnterArena />
        </CardContent>
      </Card>

      <div className="grid grid-cols-2 gap-3 text-xs">
        {[
          { icon: Crosshair, t: "Shoot & move", d: "WASD + click" },
          { icon: Shield, t: "Safe zone", d: "Shrinks every 30s" },
          { icon: Zap, t: "Gasless", d: "AA on Base" },
          { icon: Bot, t: "4–6 AI bots", d: "Aggro + storm" },
        ].map(({ icon: Icon, t, d }) => (
          <div
            key={t}
            className="flex items-start gap-2 rounded-lg border border-border/60 bg-muted/20 p-3"
          >
            <Icon className="mt-0.5 h-4 w-4 shrink-0 text-cyan-400" />
            <div>
              <p className="font-medium">{t}</p>
              <p className="text-muted-foreground">{d}</p>
            </div>
          </div>
        ))}
      </div>

      <AICompanionChat />

      <footer className="pb-6 text-center text-[11px] text-muted-foreground">
        noela-stack · MVP starter · not audited
      </footer>
    </main>
  );
}
