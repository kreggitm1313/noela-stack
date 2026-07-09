import { TelegramAuth } from "@/components/TelegramAuth";
import { WalletConnect } from "@/components/WalletConnect";
import { EnterArena } from "@/components/EnterArena";
import { AICompanionChat } from "@/components/AICompanionChat";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Crosshair, Shield, Zap, Bot } from "lucide-react";

export default function HomePage() {
  return (
    <main className="mx-auto flex min-h-dvh max-w-lg flex-col gap-8 px-4 py-8">
      <header className="animate-slideUp space-y-3 text-center pt-4">
        <p className="text-xs font-medium uppercase tracking-[0.2em] text-cyan-400/70 hover:text-cyan-400 transition-colors">
          Base · Telegram Mini App
        </p>
        <h1 className="bg-gradient-to-r from-cyan-300 via-white to-purple-400 bg-clip-text text-5xl font-bold tracking-tight text-transparent">
          NOELA Arena
        </h1>
        <p className="text-sm text-muted-foreground leading-relaxed">
          Shrinking zone · AI bots · gasless claim · Grok companion
        </p>
      </header>

      <div className="space-y-4">
        <Card className="animate-fadeIn border-border/60 bg-gradient-to-br from-card to-card/50">
          <CardHeader className="pb-3">
            <div className="flex items-center gap-2">
              <div className="flex h-6 w-6 items-center justify-center rounded-full bg-cyan-500/20 text-cyan-400 text-xs font-semibold">
                1
              </div>
              <CardTitle className="text-base">Login</CardTitle>
            </div>
            <CardDescription className="text-xs">
              Telegram → smart wallet (Account Abstraction, gasless)
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <TelegramAuth />
            <WalletConnect />
          </CardContent>
        </Card>

        <Card className="animate-fadeIn border-border/60 bg-gradient-to-br from-card to-card/50" style={{ animationDelay: '0.1s' }}>
          <CardHeader className="pb-3">
            <div className="flex items-center gap-2">
              <div className="flex h-6 w-6 items-center justify-center rounded-full bg-purple-500/20 text-purple-400 text-xs font-semibold">
                2
              </div>
              <CardTitle className="text-base">Enter Arena</CardTitle>
            </div>
            <CardDescription className="text-xs">
              On-chain entry stamp, then drop into Phaser
            </CardDescription>
          </CardHeader>
          <CardContent>
            <EnterArena />
          </CardContent>
        </Card>
      </div>

      <div className="space-y-2">
        <p className="text-xs font-medium text-muted-foreground uppercase tracking-widest pl-1">
          Game Features
        </p>
        <div className="grid grid-cols-2 gap-3 text-xs">
          {[
            { icon: Crosshair, t: "Shoot & move", d: "WASD + click" },
            { icon: Shield, t: "Safe zone", d: "Shrinks every 30s" },
            { icon: Zap, t: "Gasless", d: "AA on Base" },
            { icon: Bot, t: "4–6 AI bots", d: "Aggro + storm" },
          ].map(({ icon: Icon, t, d }) => (
            <div
              key={t}
              className="flex items-start gap-3 rounded-lg border border-border/40 bg-gradient-to-br from-muted/30 to-muted/10 p-3 hover:border-border/60 hover:bg-muted/40 transition-all duration-200"
            >
              <Icon className="mt-0.5 h-4 w-4 shrink-0 text-cyan-400" />
              <div>
                <p className="font-semibold text-foreground">{t}</p>
                <p className="text-muted-foreground">{d}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      <AICompanionChat />

      <footer className="pb-8 text-center text-[11px] text-muted-foreground/60 hover:text-muted-foreground transition-colors">
        noela-stack · MVP starter · not audited
      </footer>
    </main>
  );
}
