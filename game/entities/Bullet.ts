import Phaser from "phaser";
import { BULLET } from "../config";

export type BulletOwner = "player" | "enemy";

export class Bullet extends Phaser.Physics.Arcade.Image {
  owner: BulletOwner = "player";
  damage = BULLET.damagePlayer;
  private bornAt = 0;

  constructor(scene: Phaser.Scene, x: number, y: number) {
    super(scene, x, y, "bullet");
    scene.add.existing(this);
    scene.physics.add.existing(this);
    this.setCircle(BULLET.radius);
    this.setActive(false);
    this.setVisible(false);
  }

  fire(
    x: number,
    y: number,
    dirX: number,
    dirY: number,
    owner: BulletOwner
  ): void {
    this.owner = owner;
    this.damage = owner === "player" ? BULLET.damagePlayer : BULLET.damageEnemy;
    this.bornAt = this.scene.time.now;
    this.enableBody(true, x, y, true, true);
    this.setActive(true);
    this.setVisible(true);
    this.setTint(owner === "player" ? 0x67e8f9 : 0xfca5a5);

    const len = Math.hypot(dirX, dirY) || 1;
    const vx = (dirX / len) * BULLET.speed;
    const vy = (dirY / len) * BULLET.speed;
    const body = this.body as Phaser.Physics.Arcade.Body;
    body.setVelocity(vx, vy);
    body.setAllowGravity(false);
  }

  preUpdate(time: number, delta: number): void {
    super.preUpdate(time, delta);
    if (!this.active) return;
    if (time - this.bornAt > BULLET.lifetimeMs) {
      this.kill();
      return;
    }
    const { width, height } = this.scene.scale;
    if (this.x < -20 || this.y < -20 || this.x > width + 20 || this.y > height + 20) {
      this.kill();
    }
  }

  kill(): void {
    this.setActive(false);
    this.setVisible(false);
    this.disableBody(true, true);
  }
}

export class BulletGroup extends Phaser.Physics.Arcade.Group {
  constructor(scene: Phaser.Scene) {
    super(scene.physics.world, scene, {
      classType: Bullet,
      maxSize: 64,
      runChildUpdate: true,
    });
  }

  spawn(
    x: number,
    y: number,
    dirX: number,
    dirY: number,
    owner: BulletOwner
  ): Bullet | null {
    const b = this.getFirstDead(false) as Bullet | null;
    if (!b) {
      const created = new Bullet(this.scene, x, y);
      this.add(created);
      created.fire(x, y, dirX, dirY, owner);
      return created;
    }
    b.fire(x, y, dirX, dirY, owner);
    return b;
  }
}
