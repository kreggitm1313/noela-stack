import Phaser from "phaser";
import { ARENA, PLAYER } from "../config";
import type { BulletGroup } from "./Bullet";

export class Player extends Phaser.Physics.Arcade.Image {
  hp = PLAYER.maxHp;
  maxHp = PLAYER.maxHp;
  kills = 0;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private wasd!: {
    up: Phaser.Input.Keyboard.Key;
    down: Phaser.Input.Keyboard.Key;
    left: Phaser.Input.Keyboard.Key;
    right: Phaser.Input.Keyboard.Key;
  };
  private lastFire = 0;
  private aimPointer = new Phaser.Math.Vector2();
  private bulletGroup: BulletGroup;
  private hpBar: Phaser.GameObjects.Graphics;
  private spaceKey?: Phaser.Input.Keyboard.Key;

  constructor(scene: Phaser.Scene, x: number, y: number, bullets: BulletGroup) {
    super(scene, x, y, "player");
    this.bulletGroup = bullets;
    scene.add.existing(this);
    scene.physics.add.existing(this);
    this.setCollideWorldBounds(true);
    this.setCircle(PLAYER.radius);
    this.setDepth(10);

    const body = this.body as Phaser.Physics.Arcade.Body;
    body.setMaxSpeed(PLAYER.speed);

    if (scene.input.keyboard) {
      this.cursors = scene.input.keyboard.createCursorKeys();
      this.wasd = {
        up: scene.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.W),
        down: scene.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.S),
        left: scene.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.A),
        right: scene.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.D),
      };
      this.spaceKey = scene.input.keyboard.addKey(
        Phaser.Input.Keyboard.KeyCodes.SPACE
      );
    }

    this.hpBar = scene.add.graphics().setDepth(11);

    // Virtual aim: pointer / touch
    scene.input.on("pointermove", (p: Phaser.Input.Pointer) => {
      this.aimPointer.set(p.worldX, p.worldY);
    });
    scene.input.on("pointerdown", (p: Phaser.Input.Pointer) => {
      this.aimPointer.set(p.worldX, p.worldY);
      this.tryFire(scene.time.now);
    });
  }

  takeDamage(amount: number): boolean {
    this.hp = Math.max(0, this.hp - amount);
    this.setTintFill(0xffffff);
    this.scene.time.delayedCall(60, () => this.clearTint());
    return this.hp <= 0;
  }

  heal(amount: number): void {
    this.hp = Math.min(this.maxHp, this.hp + amount);
  }

  update(time: number, _delta: number): void {
    if (!this.active || this.hp <= 0) {
      this.setVelocity(0, 0);
      return;
    }

    let vx = 0;
    let vy = 0;
    if (this.cursors?.left.isDown || this.wasd?.left.isDown) vx -= 1;
    if (this.cursors?.right.isDown || this.wasd?.right.isDown) vx += 1;
    if (this.cursors?.up.isDown || this.wasd?.up.isDown) vy -= 1;
    if (this.cursors?.down.isDown || this.wasd?.down.isDown) vy += 1;

    // Mobile: drag left half as stick (simple)
    const pointer = this.scene.input.activePointer;
    if (pointer.isDown && pointer.x < ARENA.width * 0.4) {
      const dx = pointer.x - ARENA.width * 0.2;
      const dy = pointer.y - ARENA.height * 0.7;
      const len = Math.hypot(dx, dy) || 1;
      if (len > 12) {
        vx = dx / len;
        vy = dy / len;
      }
    }

    const len = Math.hypot(vx, vy) || 1;
    if (vx !== 0 || vy !== 0) {
      this.setVelocity((vx / len) * PLAYER.speed, (vy / len) * PLAYER.speed);
      this.setRotation(Math.atan2(vy, vx));
    } else {
      this.setVelocity(0, 0);
    }

    // Auto-fire toward aim if holding space or right-side touch
    const holdFire =
      !!this.spaceKey?.isDown ||
      (pointer.isDown && pointer.x >= ARENA.width * 0.4);

    if (holdFire) {
      this.tryFire(time);
    }

    this.drawHp();
  }

  private tryFire(time: number): void {
    if (time - this.lastFire < PLAYER.fireCooldownMs) return;
    this.lastFire = time;

    let dirX = this.aimPointer.x - this.x;
    let dirY = this.aimPointer.y - this.y;
    if (Math.hypot(dirX, dirY) < 4) {
      dirX = Math.cos(this.rotation);
      dirY = Math.sin(this.rotation);
    }
    this.bulletGroup.spawn(this.x, this.y, dirX, dirY, "player");
  }

  private drawHp(): void {
    const g = this.hpBar;
    g.clear();
    const w = 36;
    const h = 5;
    const x = this.x - w / 2;
    const y = this.y - PLAYER.radius - 12;
    g.fillStyle(0x000000, 0.5);
    g.fillRect(x, y, w, h);
    const ratio = this.hp / this.maxHp;
    g.fillStyle(ratio > 0.35 ? 0x22d3ee : 0xef4444, 1);
    g.fillRect(x, y, w * ratio, h);
  }

  destroy(fromScene?: boolean): void {
    this.hpBar.destroy();
    super.destroy(fromScene);
  }
}
