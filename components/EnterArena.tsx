"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useActiveAccount, useSendTransaction } from "thirdweb/react";
import { prepareContractCall } from "thirdweb";
import { getMatchResultContract } from "@/lib/thirdweb";
import { MATCH_RESULT_ABI } from "@/lib/contracts";
import { Button } from "@/components/ui/button";
import { Swords, Loader2 } from "lucide-react";

export function EnterArena() {
  const account = useActiveAccount();
  const router = useRouter();
  const { mutateAsync: sendTx, isPending } = useSendTransaction();
  const [error, setError] = useState<string | null>(null);
  const [skipOnchain, setSkipOnchain] = useState(false);

  async function handleEnter() {
    setError(null);

    if (!account) {
      setError("Connect wallet dulu (Telegram / guest).");
      return;
    }

    const contract = getMatchResultContract();

    // Dev path: no contract deployed yet → enter client arena
    if (!contract || skipOnchain) {
      router.push("/arena");
      return;
    }

    try {
      const tx = prepareContractCall({
        contract: {
          ...contract,
          abi: MATCH_RESULT_ABI,
        },
        method: "enterArena",
        params: [],
      });
      await sendTx(tx);
      router.push("/arena");
    } catch (e) {
      const msg = e instanceof Error ? e.message : "Enter arena failed";
      setError(msg);
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <Button
        variant="arena"
        size="lg"
        className="w-full gap-2"
        disabled={!account || isPending}
        onClick={handleEnter}
      >
        {isPending ? (
          <>
            <Loader2 className="h-5 w-5 animate-spin" />
            Entering…
          </>
        ) : (
          <>
            <Swords className="h-5 w-5" />
            Enter Arena (gasless)
          </>
        )}
      </Button>

      {!process.env.NEXT_PUBLIC_MATCH_RESULT_ADDRESS && (
        <button
          type="button"
          className="text-xs text-muted-foreground/70 hover:text-muted-foreground underline-offset-2 hover:underline transition-colors"
          onClick={() => {
            setSkipOnchain(true);
            router.push("/arena");
          }}
        >
          Skip on-chain (local play — contract not deployed)
        </button>
      )}

      {error && (
        <div className="rounded-lg bg-destructive/10 border border-destructive/20 p-3">
          <p className="text-xs text-destructive text-center">{error}</p>
        </div>
      )}
    </div>
  );
}
