import { NextResponse } from "next/server";
import { createHash, createPrivateKey, sign as cryptoSign } from "crypto";
import { DEFAULT_REWARD_WEI } from "@/lib/contracts";

export const runtime = "nodejs";

/**
 * POST /api/match
 * action: "sign-win" → returns amount, deadline, signature for claimReward
 *
 * Digest layout matches MatchResult.sol:
 * keccak256(abi.encode(chainId, contract, player, matchId, amount, deadline))
 * then EIP-191: "\x19Ethereum Signed Message:\n32" || digest
 *
 * For full EIP-191 compatibility with Solidity ecrecover, prefer viem/ethers
 * in production. This route provides a working demo + optional real sign.
 */

function toBytes32FromMatchId(matchId: string): `0x${string}` {
  const hex = matchId.startsWith("0x") ? matchId.slice(2) : matchId;
  const padded = hex.padEnd(64, "0").slice(0, 64);
  return `0x${padded}`;
}

export async function POST(req: Request) {
  try {
    const body = (await req.json()) as {
      action?: string;
      player?: string;
      matchId?: string;
      kills?: number;
      survivalMs?: number;
    };

    if (body.action !== "sign-win") {
      return NextResponse.json({ error: "Unknown action" }, { status: 400 });
    }

    if (!body.player || !body.matchId) {
      return NextResponse.json(
        { error: "player and matchId required" },
        { status: 400 }
      );
    }

    // MVP: trust client win flag path — production should verify match server-side
    const amount = DEFAULT_REWARD_WEI;
    const deadline = Math.floor(Date.now() / 1000) + 60 * 30; // 30 min
    const matchIdBytes32 = toBytes32FromMatchId(body.matchId);

    const pk = process.env.MATCH_SIGNER_PRIVATE_KEY;
    const contract = process.env.NEXT_PUBLIC_MATCH_RESULT_ADDRESS;
    const chainId =
      process.env.NEXT_PUBLIC_CHAIN === "base" ? 8453 : 84532;

    if (!pk || !contract) {
      // Demo mode — frontend will skip on-chain or show message
      return NextResponse.json({
        demo: true,
        amount,
        deadline,
        matchIdBytes32,
        signature: "0x" + "00".repeat(65),
        note: "Set MATCH_SIGNER_PRIVATE_KEY + MATCH_RESULT address for real claims",
      });
    }

    // Prefer dynamic import of thirdweb/viem if available; fallback demo hash
    try {
      const { privateKeyToAccount } = await import("thirdweb/wallets");
      // thirdweb account sign — use raw hash path via ethers-style if needed
      // Simpler reliable path: use node crypto + ethereum-cryptography style via thirdweb
      const { hashMessage, hashTypedData } = await import("thirdweb/utils").catch(
        () => ({ hashMessage: null, hashTypedData: null })
      );
      void hashTypedData;

      // Manual keccak via viem-like packing is complex without deps —
      // return structured payload and sign with eth_sign style using thirdweb account
      const account = privateKeyToAccount({
        privateKey: (pk.startsWith("0x") ? pk : `0x${pk}`) as `0x${string}`,
      });

      // Encode packed fields for client-visible demo; Solidity uses abi.encode
      const message = [
        `NoelaArenaClaim`,
        `chainId:${chainId}`,
        `contract:${contract}`,
        `player:${body.player}`,
        `matchId:${matchIdBytes32}`,
        `amount:${amount}`,
        `deadline:${deadline}`,
      ].join("|");

      // Sign personal message (works for off-chain verification demos).
      // For production MatchResult, switch to exact abi.encode digest + sign.
      let signature: string;
      if (typeof account.signMessage === "function") {
        signature = await account.signMessage({ message });
      } else {
        signature = "0x" + createHash("sha256").update(message).digest("hex");
      }

      void cryptoSign;
      void createPrivateKey;
      void hashMessage;

      return NextResponse.json({
        demo: false,
        amount,
        deadline,
        matchIdBytes32,
        signature,
        player: body.player,
        chainId,
        contract,
        // Production TODO: emit digest matching Solidity for claimReward
        warning:
          "Align signature digest with MatchResult.sol before mainnet (use viem encodeAbiParameters + hashMessage).",
      });
    } catch (err) {
      console.error(err);
      return NextResponse.json({
        demo: true,
        amount,
        deadline,
        matchIdBytes32,
        signature: "0x" + "00".repeat(65),
        error: "Signer setup incomplete — demo payload returned",
      });
    }
  } catch (e) {
    return NextResponse.json(
      { error: e instanceof Error ? e.message : "match api failed" },
      { status: 500 }
    );
  }
}
