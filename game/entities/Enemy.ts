import Phaser from "phaser";
import { ENEMY } from "../config";
import type { BulletGroup } from "./Bullet";
import type { SafeZone } from "../systems/SafeZone";
import type { Player } from "./Player";

export class Enemy extends Phaser.Physics.Arcade.Image {
  hp = ENEMY.maxHp;
  maxHp = ENEMY.maxHp;
  private bulletGroup: BulletGroup;
  private lastFire = 0;
  private wanderT = 0;
  private wanderDir = new Phaser.Math.Vector2(1, 0);
  private hpBar: Phaser.GameObjects.Graphics;

  constructor(scene: Phaser.Scene, x: number, y: number, bullets: BulletGroup) {
    super(scene, x, y, "enemy");
    this.bulletGroup = bullets;
    scene.add.existing(this);
    scene.physics.add.existing(this);
    this.setCollideWorldBounds(true);
    this.setCircle(ENEMY.radius);
    this.setDepth(9);
    this.setTint(ENEMY.color);

    const body = this.body as Phaser.Physics.Arcade.Body;
    body.setMaxSpeed(ENEMY.speed);

    this.hpBar = scene.add.graphics().setDepth(11);
  }

  takeDamage(amount: number): boolean {
    this.hp = Math.max(0, this.hp - amount);
    this.setTintFill(0xffffff);
    this.scene.time.delayedCall(50, () => {
      if (this.active) this.setTint(ENEMY.color);
    });
    if (this.hp <= 0) {
      this.die();
      return true;
    }
    return false;
  }

  private die(): void {
    this.hpBar.destroy();
    this.setActive(false);
    this.setVisible(false);
    this.disableBody(true, true);
  }

  updateAI(
    time: number,
    delta: number,
    player: Player,
    zone: SafeZone
  ): void {
    if (!this.active || this.hp <= 0) return;

    const toPlayer = new Phaser.Math.Vector2(player.x - this.x, player.y - this.y);
    const dist = toPlayer.length();

    // Prefer staying in safe zone
    let vx = 0;
    let vy = 0;
    if (!zone.isInside(this.x, this.y)) {
      const c = zone.getCenter();
      vx = c.x - this.x;
      vy = c.y - this.y;
    } else if (dist < ENEMY.aggroRange && player.active && player.hp > 0) {
      // Strafe + approach
      toPlayer.normalize();
      const strafe = new Phaser.Math.Vector2(-toPlayer.y, toPlayer.x);
      const engage = dist > 120 ? 0.85 : dist < 70 ? -0.4 : 0.15;
      vx = toPlayer.x * engage + strafe.x * 0.55;
      vy = toPlayer.y * engage + strafe.y * 0.55;

      if (time - this.lastFire > ENEMY.fireCooldownMs && dist < ENEMY.aggroRange) {
        this.lastFire = time;
        this.bulletGroup.spawn(this.x, this.y, toPlayer.x, toPlayer.y, "enemy");
      }
    } else {
      // Wander
      this.wanderT -= delta;
      if (this.wanderT <= 0) {
        this.wanderT = Phaser.Math.Between(800, 1800);
        const angle = Phaser.Math.FloatBetween(0, Math.PI * 2);
        this.wanderDir.set(Math.cos(angle), Math.sin(angle));
      }
      vx = this.wanderDir.x;
      vy = this.wanderDir.y;
    }

    const len = Math.hypot(vx, vy) || 1;
    this.setVelocity((vx / len) * ENEMY.speed, (vy / len) * ENEMY.speed);
    this.setRotation(Math.atan2(vy, vx));
    this.drawHp();
  }

  private drawHp(): void {
    const g = this.hpBar;
    g.clear();
    if (!this.active) return;
    const w = 28;
    const h = 4;
    const x = this.x - w / 2;
    const y = this.y - ENEMY.radius - 10;
    g.fillStyle(0x000000, 0.45);
    g.fillRect(x, y, w, h);
    g.fillStyle(0xef4444, 1);
    g.fillRect(x, y, w * (this.hp / this.maxHp), h);
  }

  destroy(fromScene?: boolean): void {
    this.hpBar?.destroy();
    super.destroy(fromScene);
  }
}
