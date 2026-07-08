"use client";

import { useEffect, useRef } from "react";
import type { MatchEndPayload } from "@/game/config";

type Props = {
  onMatchEnd?: (payload: MatchEndPayload) => void;
};

/**
 * Dynamically loads Phaser on the client only (no SSR).
 */
export function GameCanvas({ onMatchEnd }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const gameRef = useRef<{ destroy: (removeCanvas?: boolean) => void } | null>(
    null
  );
  const cbRef = useRef(onMatchEnd);
  cbRef.current = onMatchEnd;

  useEffect(() => {
    if (!containerRef.current || gameRef.current) return;
    let cancelled = false;

    (async () => {
      const { createGame } = await import("@/game/main");
      if (cancelled || !containerRef.current) return;

      const game = createGame({
        parent: containerRef.current,
        onMatchEnd: (payload) => cbRef.current?.(payload),
      });
      gameRef.current = game;
    })();

    const onEvent = (e: Event) => {
      const detail = (e as CustomEvent<MatchEndPayload>).detail;
      if (detail) cbRef.current?.(detail);
    };
    window.addEventListener("noela-match-end", onEvent);

    return () => {
      cancelled = true;
      window.removeEventListener("noela-match-end", onEvent);
      gameRef.current?.destroy(true);
      gameRef.current = null;
    };
  }, []);

  return (
    <div className="relative w-full overflow-hidden rounded-xl border border-cyan-500/20 bg-slate-950 shadow-glow">
      <div
        ref={containerRef}
        id="noela-phaser"
        className="mx-auto aspect-[960/640] w-full max-w-[960px]"
      />
    </div>
  );
}
