"use client";

import { useEffect, useState } from "react";
import { initTelegram, isInsideTelegram, type TelegramUser } from "@/lib/telegram";
import { BadgeCheck, Smartphone } from "lucide-react";

export function TelegramAuth({
  onUser,
}: {
  onUser?: (user: TelegramUser | null) => void;
}) {
  const [user, setUser] = useState<TelegramUser | null>(null);
  const [inside, setInside] = useState(false);

  useEffect(() => {
    // Telegram WebApp script injects window.Telegram
    const u = initTelegram();
    setUser(u);
    setInside(isInsideTelegram());
    onUser?.(u);
  }, [onUser]);

  if (user) {
    return (
      <div className="flex items-center gap-2 rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-3 py-2 text-sm">
        <BadgeCheck className="h-4 w-4 text-cyan-400" />
        <span>
          {user.first_name}
          {user.username ? (
            <span className="text-muted-foreground"> @{user.username}</span>
          ) : null}
        </span>
      </div>
    );
  }

  return (
    <div className="flex items-center gap-2 rounded-lg border border-border bg-muted/40 px-3 py-2 text-sm text-muted-foreground">
      <Smartphone className="h-4 w-4" />
      <span>
        {inside
          ? "Menunggu data Telegram…"
          : "Buka via Telegram Mini App, atau login wallet di bawah (dev mode)"}
      </span>
    </div>
  );
}
