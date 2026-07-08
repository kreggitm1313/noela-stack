import Phaser from "phaser";
import { ARENA, ENEMY, type MatchEndPayload } from "../config";
import { Player } from "../entities/Player";
import { Enemy } from "../entities/Enemy";
import { Bullet, BulletGroup } from "../entities/Bullet";
import { SafeZone } from "../systems/SafeZone";

export class ArenaScene extends Phaser.Scene {
  private player!: Player;
  private enemies: Enemy[] = [];
  private bullets!: BulletGroup;
  private zone!: SafeZone;
  private hud!: Phaser.GameObjects.Text;
  private startedAt = 0;
  private ended = false;
  private onMatchEnd?: (payload: MatchEndPayload) => void;

  constructor() {
    super("ArenaScene");
  }

  init(): void {
    this.ended = false;
    this.enemies = [];
  }

  create(): void {
    this.onMatchEnd =
      (this.game.registry.get("onMatchEnd") as
        | ((payload: MatchEndPayload) => void)
        | null) ?? undefined;

    this.add.image(ARENA.width / 2, ARENA.height / 2, "floor").setDepth(0);
    this.physics.world.setBounds(0, 0, ARENA.width, ARENA.height);

    this.bullets = new BulletGroup(this);
    this.zone = new SafeZone(this);

    this.player = new Player(
      this,
      ARENA.width / 2,
      ARENA.height / 2,
      this.bullets
    );

    const count = Phaser.Math.Between(ENEMY.countMin, ENEMY.countMax);
    for (let i = 0; i < count; i++) {
      const angle = (i / count) * Math.PI * 2 + Math.random() * 0.4;
      const dist = 180 + Math.random() * 120;
      const x = Phaser.Math.Clamp(
        ARENA.width / 2 + Math.cos(angle) * dist,
        40,
        ARENA.width - 40
      );
      const y = Phaser.Math.Clamp(
        ARENA.height / 2 + Math.sin(angle) * dist,
        40,
        ARENA.height - 40
      );
      this.enemies.push(new Enemy(this, x, y, this.bullets));
    }

    // Bullet hits
    this.physics.add.overlap(
      this.bullets,
      this.player,
      (bulletObj) => {
        const b = bulletObj as Bullet;
        if (!b.active || b.owner !== "enemy") return;
        b.kill();
        if (this.player.takeDamage(b.damage)) this.endMatch(false);
      },
      undefined,
      this
    );

    this.enemies.forEach((enemy) => {
      this.physics.add.overlap(
        this.bullets,
        enemy,
        (bulletObj, enemyObj) => {
          const b = bulletObj as Bullet;
          const e = enemyObj as Enemy;
          if (!b.active || b.owner !== "player" || !e.active) return;
          b.kill();
          if (e.takeDamage(b.damage)) {
            this.player.kills += 1;
            this.checkWin();
          }
        },
        undefined,
        this
      );
    });

    this.hud = this.add
      .text(12, 10, "", {
        fontFamily: "monospace",
        fontSize: "13px",
        color: "#e2e8f0",
        backgroundColor: "#020617aa",
        padding: { x: 8, y: 6 },
      })
      .setScrollFactor(0)
      .setDepth(100);

    this.add
      .text(ARENA.width / 2, ARENA.height - 18, "WASD/Arrows move · Click/Space shoot · Stay in yellow zone", {
        fontFamily: "system-ui",
        fontSize: "11px",
        color: "#94a3b8",
      })
      .setOrigin(0.5)
      .setDepth(100);

    this.startedAt = this.time.now;
  }

  update(time: number, delta: number): void {
    if (this.ended) return;

    this.zone.update(time, delta);
    this.player.update(time, delta);

    // Storm damage
    const storm = this.zone.stormDamage(delta, this.player.x, this.player.y);
    if (storm > 0 && this.player.takeDamage(storm)) {
      this.endMatch(false);
      return;
    }

    for (const e of this.enemies) {
      if (!e.active) continue;
      e.updateAI(time, delta, this.player, this.zone);
      const eStorm = this.zone.stormDamage(delta, e.x, e.y);
      if (eStorm > 0) e.takeDamage(eStorm);
    }

    const alive = this.enemies.filter((e) => e.active && e.hp > 0).length;
    const sec = Math.ceil(this.zone.getMsToNextShrink() / 1000);
    this.hud.setText(
      [
        `HP ${Math.ceil(this.player.hp)}/${this.player.maxHp}`,
        `Kills ${this.player.kills}`,
        `Enemies ${alive}`,
        `Zone W${this.zone.getWave()} · next shrink ${sec}s`,
        this.zone.isInside(this.player.x, this.player.y) ? "IN ZONE" : "⚠ STORM",
      ].join("  |  ")
    );
  }

  private checkWin(): void {
    const alive = this.enemies.some((e) => e.active && e.hp > 0);
    if (!alive) this.endMatch(true);
  }

  private endMatch(won: boolean): void {
    if (this.ended) return;
    this.ended = true;
    this.player.setVelocity(0, 0);

    const survivalMs = this.time.now - this.startedAt;
    const bytes = new Uint8Array(16);
    if (typeof crypto !== "undefined" && crypto.getRandomValues) {
      crypto.getRandomValues(bytes);
    } else {
      for (let i = 0; i < 16; i++) bytes[i] = Math.floor(Math.random() * 256);
    }
    const matchId = `0x${Array.from(bytes)
      .map((b) => b.toString(16).padStart(2, "0"))
      .join("")}`;

    const overlay = this.add
      .rectangle(ARENA.width / 2, ARENA.height / 2, ARENA.width, ARENA.height, 0x000000, 0.65)
      .setDepth(200);
    this.add
      .text(ARENA.width / 2, ARENA.height / 2 - 20, won ? "VICTORY ROYALE" : "ELIMINATED", {
        fontFamily: "system-ui",
        fontSize: "36px",
        fontStyle: "bold",
        color: won ? "#22d3ee" : "#ef4444",
      })
      .setOrigin(0.5)
      .setDepth(201);
    this.add
      .text(
        ARENA.width / 2,
        ARENA.height / 2 + 24,
        `${this.player.kills} kills · ${Math.round(survivalMs / 1000)}s`,
        { fontFamily: "monospace", fontSize: "14px", color: "#cbd5e1" }
      )
      .setOrigin(0.5)
      .setDepth(201);

    const payload: MatchEndPayload = {
      won,
      kills: this.player.kills,
      survivalMs,
      matchId,
    };

    this.time.delayedCall(600, () => {
      this.onMatchEnd?.(payload);
      // Also post to parent for React bridge
      if (typeof window !== "undefined") {
        window.dispatchEvent(new CustomEvent("noela-match-end", { detail: payload }));
      }
    });

    void overlay;
  }
}
