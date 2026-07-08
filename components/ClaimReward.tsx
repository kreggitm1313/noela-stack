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
    <div className="flex flex-col gap-2 rounded-xl border border-cyan-500/30 bg-cyan-500/5 p-4">
      <div className="flex items-center gap-2 text-sm font-medium text-cyan-300">
        <Gift className="h-4 w-4" />
        Victory — claim ERC-20 reward
      </div>
      <p className="text-xs text-muted-foreground">
        Match {result.matchId.slice(0, 12)}… · {result.kills} kills
      </p>
      <Button
        variant="arena"
        disabled={isPending || status === "ok"}
        onClick={handleClaim}
      >
        {isPending ? (
          <Loader2 className="h-4 w-4 animate-spin" />
        ) : status === "ok" ? (
          <CheckCircle2 className="h-4 w-4" />
        ) : (
          <Gift className="h-4 w-4" />
        )}
        {status === "ok" ? "Claimed" : "Claim Reward (gasless)"}
      </Button>
      {message && (
        <p
          className={`text-xs ${
            status === "err" ? "text-destructive" : "text-emerald-400"
          }`}
        >
          {message}
        </p>
      )}
    </div>
  );
}
