"use client";

import { ConnectButton, useActiveAccount } from "thirdweb/react";
import { client, wallets, chain } from "@/lib/thirdweb";
import { shortAddress } from "@/lib/utils";

export function WalletConnect() {
  const account = useActiveAccount();

  return (
    <div className="flex flex-col gap-3">
      <ConnectButton
        client={client}
        wallets={wallets}
        chain={chain}
        connectButton={{
          label: "Login · Gasless Smart Wallet",
          className: "!w-full",
        }}
        connectModal={{
          size: "compact",
          title: "NOELA Arena",
          showThirdwebBranding: false,
        }}
      />
      {account && (
        <div className="flex items-center justify-between gap-2 rounded-lg bg-gradient-to-r from-cyan-500/10 to-cyan-500/5 p-3 border border-cyan-500/20">
          <div className="min-w-0">
            <p className="text-xs text-muted-foreground">Smart Wallet</p>
            <p className="font-mono text-sm text-cyan-300">
              {shortAddress(account.address)}
            </p>
          </div>
          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-500/20 border border-emerald-500/40 whitespace-nowrap">
            <div className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
            <span className="text-xs font-medium text-emerald-300">AA Ready</span>
          </div>
        </div>
      )}
    </div>
  );
}
