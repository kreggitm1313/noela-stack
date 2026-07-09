"use client";

import { useState } from "react";
import Link from "next/link";
import { GameCanvas } from "@/components/GameCanvas";
import { ClaimReward } from "@/components/ClaimReward";
import { AICompanionChat } from "@/components/AICompanionChat";
import { Button } from "@/components/ui/button";
import type { MatchEndPayload } from "@/game/config";
import { ArrowLeft } from "lucide-react";

export default function ArenaPage() {
  const [result, setResult] = useState<MatchEndPayload | null>(null);

  return (
    <main className="mx-auto flex min-h-dvh max-w-5xl flex-col gap-6 px-3 py-6">
      <div className="flex items-center justify-between gap-4 rounded-lg bg-gradient-to-r from-background/40 to-background/20 px-4 py-3 border border-border/30">
        <Button 
          variant="ghost" 
          size="sm" 
          asChild
          className="hover:bg-cyan-500/10 hover:text-cyan-300 transition-colors"
        >
          <Link href="/" className="flex items-center gap-2">
            <ArrowLeft className="h-4 w-4" /> 
            <span>Lobby</span>
          </Link>
        </Button>
        <h1 className="text-center text-lg font-bold bg-gradient-to-r from-cyan-300 via-purple-300 to-cyan-300 bg-clip-text text-transparent">
          LIVE ARENA
        </h1>
        <div className="w-20" />
      </div>

      <div className="rounded-xl overflow-hidden border border-border/40 shadow-lg">
        <GameCanvas onMatchEnd={setResult} />
      </div>

      {result && (
        <div className="mx-auto w-full max-w-md space-y-4 animate-slideUp">
          <ClaimReward result={result} />
          {result.won ? null : (
            <Button
              variant="arena"
              size="lg"
              className="w-full"
              onClick={() => window.location.reload()}
            >
              Play Again
            </Button>
          )}
        </div>
      )}

      <div className="mx-auto w-full max-w-md">
        <AICompanionChat />
      </div>
    </main>
  );
}
