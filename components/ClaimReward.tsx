"use client";

import { useState } from "react";
import { useActiveAccount, useSendTransaction } from "thirdweb/react";
import { prepareContractCall } from "thirdweb";
import { getMatchResultContract } from "@/lib/thirdweb";
import { MATCH_RESULT_ABI } from "@/lib/contracts";
import { Button } from "@/components/ui/button";
import { Gift, Loader2, CheckCircle2 } from "lucide-react";
import type { MatchEndPayload } from "@/game/config";

type Props = {
  result: MatchEndPayload | null;
};

export function ClaimReward({ result }: Props) {
  const account = useActiveAccount();
  const { mutateAsync: sendTx, isPending } = useSendTransaction();
  const [status, setStatus] = useState<"idle" | "ok" | "err">("idle");
  const [message, setMessage] = useState<string | null>(null);

  if (!result?.won) {
    if (result && !result.won) {
      return (
        <p className="text-center text-sm text-muted-foreground">
          Kalah kali ini — enter arena lagi dan jaga zone.
        </p>
      );
    }
    return null;
  }

  async function handleClaim() {
    setStatus("idle");
    setMessage(null);

    if (!account) {
      setStatus("err");
      setMessage("Wallet belum connect.");
      return;
    }

    try {
      // Ask backend for EIP-191 signature over match result
      const res = await fetch("/api/match", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          action: "sign-win",
          player: account.address,
          matchId: result!.matchId,
          kills: result!.kills,
          survivalMs: result!.survivalMs,
        }),
      });
      const data = (await res.json()) as {
        amount?: string;
        deadline?: number;
        signature?: string;
        matchIdBytes32?: string;
        error?: string;
        demo?: boolean;
      };

      if (!res.ok) {
        throw new Error(data.error || "Sign failed");
      }

      const contract = getMatchResultContract();
      if (!contract || data.demo) {
        setStatus("ok");
        setMessage(
          data.demo
            ? `Demo claim OK — reward ${data.amount || "1e18"} wei (deploy contract untuk on-chain).`
            : "MatchResult address belum di-set."
        );
        return;
      }

      const tx = prepareContractCall({
        contract: {
          ...contract,
          abi: MATCH_RESULT_ABI,
        },
        method: "claimReward",
        params: [
          data.matchIdBytes32 as `0x${string}`,
          BigInt(data.amount || "0"),
          BigInt(data.deadline || 0),
          data.signature as `0x${string}`,
        ],
      });

      await sendTx(tx);
      setStatus("ok");
      setMessage("Reward claimed (gasless) ✨");
    } catch (e) {
      setStatus("err");
      setMessage(e instanceof Error ? e.message : "Claim failed");
    }
  }

  return (
    <div className="flex flex-col gap-3 rounded-xl border border-cyan-500/40 bg-gradient-to-br from-cyan-500/10 to-cyan-500/5 p-4 shadow-lg shadow-cyan-500/10 hover:border-cyan-500/60 hover:shadow-xl hover:shadow-cyan-500/15 transition-all duration-300 animate-slideUp">
      <div className="flex items-center gap-3">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-cyan-500/20 text-cyan-300">
          <Gift className="h-4 w-4" />
        </div>
        <div className="flex-1">
          <p className="text-sm font-semibold text-cyan-200">Victory! 🎉</p>
          <p className="text-xs text-muted-foreground">
            Claim your ERC-20 reward gaslessly
          </p>
        </div>
      </div>
      
      <div className="space-y-1.5 rounded-lg bg-background/40 p-3">
        <div className="flex justify-between items-center text-xs">
          <span className="text-muted-foreground">Match ID</span>
          <span className="font-mono text-cyan-300/70">{result.matchId.slice(0, 12)}…</span>
        </div>
        <div className="flex justify-between items-center text-xs">
          <span className="text-muted-foreground">Kills</span>
          <span className="font-semibold text-purple-300">{result.kills}</span>
        </div>
      </div>

      <Button
        variant="arena"
        className="w-full"
        disabled={isPending || status === "ok"}
        onClick={handleClaim}
      >
        {isPending ? (
          <>
            <Loader2 className="h-4 w-4 animate-spin" />
            Claiming…
          </>
        ) : status === "ok" ? (
          <>
            <CheckCircle2 className="h-4 w-4" />
            Claimed!
          </>
        ) : (
          <>
            <Gift className="h-4 w-4" />
            Claim Reward (gasless)
          </>
        )}
      </Button>
      
      {message && (
        <p
          className={`text-xs text-center p-2 rounded-lg transition-all ${
            status === "err" 
              ? "text-destructive bg-destructive/10 border border-destructive/20" 
              : "text-emerald-400 bg-emerald-500/10 border border-emerald-500/20"
          }`}
        >
          {message}
        </p>
      )}
    </div>
  );
}
