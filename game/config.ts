export const ARENA = {
  width: 960,
  height: 640,
  worldPadding: 32,
} as const;

export const PLAYER = {
  speed: 200,
  radius: 14,
  maxHp: 100,
  fireCooldownMs: 220,
  color: 0x22d3ee,
} as const;

export const ENEMY = {
  countMin: 4,
  countMax: 6,
  speed: 110,
  radius: 12,
  maxHp: 60,
  fireCooldownMs: 700,
  aggroRange: 280,
  color: 0xef4444,
} as const;

export const BULLET = {
  speed: 420,
  radius: 4,
  damagePlayer: 20,
  damageEnemy: 12,
  lifetimeMs: 1600,
} as const;

/** Safe zone shrinks every intervalMs toward minRadius. */
export const SAFE_ZONE = {
  startRadius: 320,
  minRadius: 70,
  intervalMs: 30_000,
  shrinkDurationMs: 8_000,
  stormDps: 12, // damage per second outside zone
  color: 0xfbbf24,
  stormColor: 0x7f1d1d,
} as const;

export type MatchEndPayload = {
  won: boolean;
  kills: number;
  survivalMs: number;
  matchId: string;
};
