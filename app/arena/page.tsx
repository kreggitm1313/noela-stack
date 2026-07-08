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
    <main className="mx-auto flex min-h-dvh max-w-5xl flex-col gap-4 px-3 py-4">
      <div className="flex items-center justify-between gap-2">
        <Button variant="ghost" size="sm" asChild>
          <Link href="/">
            <ArrowLeft className="h-4 w-4" /> Lobby
          </Link>
        </Button>
        <h1 className="text-sm font-semibold tracking-wide text-cyan-300">
          LIVE ARENA
        </h1>
        <div className="w-16" />
      </div>

      <GameCanvas onMatchEnd={setResult} />

      {result && (
        <div className="mx-auto w-full max-w-md space-y-3">
          <ClaimReward result={result} />
          {result.won ? null : (
            <Button
              variant="arena"
              className="w-full"
              onClick={() => window.location.reload()}
            >
              Play again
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
