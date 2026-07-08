"use client";

import { ConnectButton, useActiveAccount } from "thirdweb/react";
import { client, wallets, chain } from "@/lib/thirdweb";
import { shortAddress } from "@/lib/utils";

export function WalletConnect() {
  const account = useActiveAccount();

  return (
    <div className="flex flex-col gap-2">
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
        <p className="text-center text-xs text-muted-foreground">
          Smart wallet:{" "}
          <span className="font-mono text-cyan-400">
            {shortAddress(account.address)}
          </span>
          <span className="ml-2 rounded bg-emerald-500/15 px-1.5 py-0.5 text-emerald-400">
            AA gasless ready
          </span>
        </p>
      )}
    </div>
  );
}
