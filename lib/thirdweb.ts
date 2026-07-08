"use client";

import { createThirdwebClient, defineChain, getContract } from "thirdweb";
import { base, baseSepolia } from "thirdweb/chains";
import { inAppWallet, createWallet } from "thirdweb/wallets";

const clientId = process.env.NEXT_PUBLIC_THIRDWEB_CLIENT_ID || "";

export const client = createThirdwebClient({
  clientId: clientId || "placeholder_client_id",
});

export const chain =
  process.env.NEXT_PUBLIC_CHAIN === "base" ? base : baseSepolia;

export const chainId = chain.id;

/** In-app wallet with Account Abstraction for gasless txs on Base. */
export const wallets = [
  inAppWallet({
    auth: {
      options: ["telegram", "google", "email", "guest"],
    },
    executionMode: {
      mode: "EIP4337",
      smartAccount: {
        chain,
        sponsorGas: process.env.NEXT_PUBLIC_GASLESS !== "false",
      },
    },
  }),
  createWallet("io.metamask"),
  createWallet("com.coinbase.wallet"),
];

export function getNoelaTokenContract() {
  const address = process.env.NEXT_PUBLIC_NOELA_TOKEN_ADDRESS as
    | `0x${string}`
    | undefined;
  if (!address) return null;
  return getContract({ client, chain, address });
}

export function getMatchResultContract() {
  const address = process.env.NEXT_PUBLIC_MATCH_RESULT_ADDRESS as
    | `0x${string}`
    | undefined;
  if (!address) return null;
  return getContract({ client, chain, address });
}

export { base, baseSepolia, defineChain };
