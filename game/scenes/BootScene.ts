import Phaser from "phaser";
import { ARENA, PLAYER, ENEMY, BULLET } from "../config";

/** Generates simple circle textures — no external art required. */
export class BootScene extends Phaser.Scene {
  constructor() {
    super("BootScene");
  }

  create(): void {
    this.makeCircleTexture("player", PLAYER.radius, 0x22d3ee, 0x0891b2);
    this.makeCircleTexture("enemy", ENEMY.radius, 0xef4444, 0x991b1b);
    this.makeCircleTexture("bullet", BULLET.radius, 0xf0f9ff, 0x67e8f9);
    this.makeRectTexture("floor", ARENA.width, ARENA.height, 0x0b1220);

    this.scene.start("ArenaScene");
  }

  private makeCircleTexture(
    key: string,
    radius: number,
    fill: number,
    stroke: number
  ): void {
    const size = radius * 2 + 4;
    const g = this.make.graphics({ x: 0, y: 0 });
    g.fillStyle(fill, 1);
    g.fillCircle(size / 2, size / 2, radius);
    g.lineStyle(2, stroke, 1);
    g.strokeCircle(size / 2, size / 2, radius);
    // direction notch
    g.fillStyle(0xffffff, 0.85);
    g.fillTriangle(
      size / 2 + radius * 0.2,
      size / 2 - 3,
      size / 2 + radius * 0.2,
      size / 2 + 3,
      size / 2 + radius * 0.85,
      size / 2
    );
    g.generateTexture(key, size, size);
    g.destroy();
  }

  private makeRectTexture(
    key: string,
    w: number,
    h: number,
    color: number
  ): void {
    const g = this.make.graphics({ x: 0, y: 0 });
    g.fillStyle(color, 1);
    g.fillRect(0, 0, w, h);
    // grid
    g.lineStyle(1, 0x1e293b, 0.6);
    for (let x = 0; x < w; x += 40) g.lineBetween(x, 0, x, h);
    for (let y = 0; y < h; y += 40) g.lineBetween(0, y, w, y);
    g.generateTexture(key, w, h);
    g.destroy();
  }
}
