import Phaser from "phaser";
import { ARENA, type MatchEndPayload } from "./config";
import { BootScene } from "./scenes/BootScene";
import { ArenaScene } from "./scenes/ArenaScene";

export type CreateGameOptions = {
  parent: string | HTMLElement;
  onMatchEnd?: (payload: MatchEndPayload) => void;
};

export function createGame(options: CreateGameOptions): Phaser.Game {
  const game = new Phaser.Game({
    type: Phaser.AUTO,
    width: ARENA.width,
    height: ARENA.height,
    parent: options.parent,
    backgroundColor: "#020617",
    physics: {
      default: "arcade",
      arcade: {
        gravity: { x: 0, y: 0 },
        debug: false,
      },
    },
    scale: {
      mode: Phaser.Scale.FIT,
      autoCenter: Phaser.Scale.CENTER_BOTH,
    },
    scene: [BootScene, ArenaScene],
    input: {
      activePointers: 2,
    },
  });

  game.registry.set("onMatchEnd", options.onMatchEnd ?? null);

  return game;
}

export type { MatchEndPayload };
export { ARENA };
