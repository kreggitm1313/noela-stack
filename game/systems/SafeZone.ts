import Phaser from "phaser";
import { ARENA, SAFE_ZONE } from "../config";

/**
 * PUBG-inspired shrinking safe zone.
 * Every `intervalMs` the target radius shrinks; zone center can drift slightly.
 */
export class SafeZone {
  private scene: Phaser.Scene;
  private graphics: Phaser.GameObjects.Graphics;
  private center: Phaser.Math.Vector2;
  private radius: number;
  private targetRadius: number;
  private nextShrinkAt: number;
  private shrinking = false;
  private shrinkFrom = 0;
  private shrinkTo = 0;
  private shrinkStartedAt = 0;
  private wave = 0;

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
    this.graphics = scene.add.graphics().setDepth(5);
    this.center = new Phaser.Math.Vector2(ARENA.width / 2, ARENA.height / 2);
    this.radius = SAFE_ZONE.startRadius;
    this.targetRadius = SAFE_ZONE.startRadius;
    this.nextShrinkAt = scene.time.now + SAFE_ZONE.intervalMs;
  }

  getCenter(): Phaser.Math.Vector2 {
    return this.center.clone();
  }

  getRadius(): number {
    return this.radius;
  }

  getWave(): number {
    return this.wave;
  }

  getMsToNextShrink(): number {
    if (this.shrinking) return 0;
    return Math.max(0, this.nextShrinkAt - this.scene.time.now);
  }

  isInside(x: number, y: number): boolean {
    return Phaser.Math.Distance.Between(x, y, this.center.x, this.center.y) <= this.radius;
  }

  update(time: number, delta: number): void {
    if (!this.shrinking && time >= this.nextShrinkAt && this.radius > SAFE_ZONE.minRadius) {
      this.startShrink(time);
    }

    if (this.shrinking) {
      const t = Phaser.Math.Clamp(
        (time - this.shrinkStartedAt) / SAFE_ZONE.shrinkDurationMs,
        0,
        1
      );
      const eased = Phaser.Math.Easing.Sine.InOut(t);
      this.radius = Phaser.Math.Linear(this.shrinkFrom, this.shrinkTo, eased);
      if (t >= 1) {
        this.shrinking = false;
        this.radius = this.shrinkTo;
        this.targetRadius = this.shrinkTo;
        this.nextShrinkAt = time + SAFE_ZONE.intervalMs;
      }
    }

    this.draw(time);
  }

  /** Storm DPS if entity is outside the circle. */
  stormDamage(deltaMs: number, x: number, y: number): number {
    if (this.isInside(x, y)) return 0;
    return (SAFE_ZONE.stormDps * deltaMs) / 1000;
  }

  private startShrink(time: number): void {
    this.wave += 1;
    this.shrinking = true;
    this.shrinkStartedAt = time;
    this.shrinkFrom = this.radius;
    this.shrinkTo = Math.max(
      SAFE_ZONE.minRadius,
      this.radius * 0.72
    );

    // Drift center slightly toward a random inner point (still on map)
    const margin = this.shrinkTo + 20;
    const nx = Phaser.Math.Clamp(
      this.center.x + Phaser.Math.Between(-80, 80),
      margin,
      ARENA.width - margin
    );
    const ny = Phaser.Math.Clamp(
      this.center.y + Phaser.Math.Between(-60, 60),
      margin,
      ARENA.height - margin
    );
    this.center.set(nx, ny);
  }

  private draw(time: number): void {
    const g = this.graphics;
    g.clear();

    // Outer storm rings (visual only — damage uses isInside)
    const maxR = Math.hypot(ARENA.width, ARENA.height);
    for (let r = this.radius + 18; r < maxR; r += 28) {
      const alpha = Math.min(0.22, 0.04 + (r - this.radius) / 800);
      g.lineStyle(18, SAFE_ZONE.stormColor, alpha);
      g.strokeCircle(this.center.x, this.center.y, r);
    }

    // Safe area soft fill
    g.fillStyle(0x22d3ee, 0.05);
    g.fillCircle(this.center.x, this.center.y, this.radius);

    // Border pulse when about to shrink
    const urgent = !this.shrinking && this.getMsToNextShrink() < 5000;
    const pulse = urgent ? 0.55 + Math.sin(time / 120) * 0.25 : 0.95;
    g.lineStyle(3, SAFE_ZONE.color, pulse);
    g.strokeCircle(this.center.x, this.center.y, this.radius);

    if (this.shrinking) {
      g.lineStyle(2, 0xf97316, 0.75);
      g.strokeCircle(this.center.x, this.center.y, this.shrinkTo);
    }
  }

  destroy(): void {
    this.graphics.destroy();
  }
}
