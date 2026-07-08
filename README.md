# noela-stack

**Telegram Mini App** battle arena (PUBG-inspired shrinking zone) on **Base**, with **gasless Account Abstraction** wallets (thirdweb v5) and a **Grok-powered AI companion**.

> MVP starter — clean monorepo, not production-audited.

## Features

| # | Feature | Status |
|---|---------|--------|
| 1 | Telegram login → gasless smart wallet | thirdweb `inAppWallet` + EIP-4337 |
| 2 | Enter Arena (gasless) | `MatchResult.enterArena()` |
| 3 | Phaser 3 arena | Move, shoot, zone every 30s, 4–6 AI bots |
| 4 | Win → claim ERC-20 | `MatchResult.claimReward` + `/api/match` |
| 5 | AI Companion chat | Grok / xAI via `/api/chat` |

## Folder structure

```
noela-stack/
├── app/                 # Next.js 15 App Router (lobby, arena, API)
├── game/                # Phaser 3 (SafeZone, Player, Enemy, bullets)
├── contracts/           # NoelaToken (ERC-20) + MatchResult
├── bot/                 # Optional Telegram bot worker
├── components/          # UI + Wallet + Claim + AICompanionChat
├── lib/                 # thirdweb, telegram, grok, ABIs
├── public/
├── scripts/setup-git.sh
├── package.json
├── .env.example
└── README.md
```

## Tech stack

- **Next.js 15** + TypeScript + Tailwind + shadcn/ui-style components  
- **Phaser 3** top-down arena  
- **thirdweb SDK v5** Account Abstraction (gasless)  
- **Base / Base Sepolia**  
- **Solidity 0.8.24** simple ERC-20 + match claim  
- **xAI Grok API** companion (OpenAI-compatible)

## Quick start (local / Termux)

### Requirements

- Node.js **≥ 18.18** (Termux: `pkg install nodejs git`)
- npm 10+
- thirdweb account + Client ID  
- (Optional) xAI API key, Telegram bot token, deployed contracts  

### Install

```bash
git clone git@github.com:kreggitm1313/noela-stack.git
cd noela-stack
cp .env.example .env.local
# edit .env.local — at minimum NEXT_PUBLIC_THIRDWEB_CLIENT_ID
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

**Without contracts:** use *Skip on-chain (local play)* on the lobby to enter the Phaser arena.

### Termux notes

```bash
pkg update && pkg install nodejs git openssh
# if build tools needed:
pkg install python make clang
cd noela-stack
npm install
npm run dev -- -H 0.0.0.0
```

Use a tunnel (Cloudflare Tunnel / ngrok) so Telegram WebApp can load HTTPS.

## Environment

Copy `.env.example` → `.env.local`:

| Variable | Purpose |
|----------|---------|
| `NEXT_PUBLIC_THIRDWEB_CLIENT_ID` | thirdweb dashboard client |
| `NEXT_PUBLIC_GASLESS` | `true` = sponsor gas (AA) |
| `NEXT_PUBLIC_NOELA_TOKEN_ADDRESS` | after deploy |
| `NEXT_PUBLIC_MATCH_RESULT_ADDRESS` | after deploy |
| `XAI_API_KEY` | Grok companion |
| `TELEGRAM_BOT_TOKEN` | optional bot worker |
| `MATCH_SIGNER_PRIVATE_KEY` | signs win claims |
| `DEPLOYER_PRIVATE_KEY` | Hardhat deploy only |

## Contracts

```bash
# from repo root (hardhat is a root devDependency)
npm run contracts:compile
# set DEPLOYER_PRIVATE_KEY + BASE_SEPOLIA_RPC_URL
npm run contracts:deploy
```

Paste printed addresses into `.env.local`.

### Flow

1. Player AA wallet calls `enterArena()` (gasless).  
2. Client match ends in Phaser → `POST /api/match` with `sign-win`.  
3. Player calls `claimReward(matchId, amount, deadline, signature)` (gasless).  
4. `MatchResult` mints `NOELA` ERC-20 to the player.

> Align `/api/match` digest with `MatchResult.sol` (`abi.encode` + EIP-191) before mainnet. MVP returns a demo payload when signer/env is incomplete.

## Phaser game

- **WASD / arrows** move · **click / space** shoot  
- **Safe zone** shrinks every **30s** (see `game/systems/SafeZone.ts`)  
- **4–6 AI bots** aggro, strafe, shoot, flee storm (`game/entities/Enemy.ts`)  
- Storm DPS outside the circle  

## AI companion

- UI: `components/AICompanionChat.tsx`  
- API: `app/api/chat/route.ts` → `lib/grok.ts`  
- Fallback tips if `XAI_API_KEY` is missing  
- Designed to split into multi-agent roles later (scout / strategist / hype)

## Telegram Mini App

1. [@BotFather](https://t.me/BotFather) → create bot → **Menu Button** / **Web App** URL  
2. Point URL to your **HTTPS** deploy (Vercel)  
3. thirdweb: enable **Telegram** auth for in-app wallets  
4. Optional: `npm run bot:dev` for chat companion + deep link  

## Deploy on Vercel

1. Import `kreggitm1313/noela-stack` in Vercel  
2. Framework: **Next.js**  
3. Add env vars from `.env.example` (never commit secrets)  
4. Deploy → set Telegram WebApp URL to `https://<project>.vercel.app`  
5. Enable thirdweb gas sponsorship for Base Sepolia / Base  

```bash
npx vercel
```

## Scripts

| Command | Description |
|---------|-------------|
| `npm run dev` | Next.js dev server |
| `npm run build` | Production build |
| `npm run contracts:compile` | Hardhat compile |
| `npm run contracts:deploy` | Deploy Base Sepolia |
| `npm run bot:dev` | Telegram bot poller |
| `npm run setup:git` | Configure git user + SSH remote |

## Security

- Never commit `.env` / private keys / PATs  
- Prefer **SSH keys** for GitHub over Personal Access Tokens  
- Contracts are **not audited** — testnet only until review  
- Match signing must be server-authoritative before mainnet rewards  

---

## Git Setup

Exact commands for **this** repository:

**User email:** `regibluekill@gmail.com`  
**Remote (SSH):** `git@github.com:kreggitm1313/noela-stack.git`

### Recommended: SSH key (bukan PAT)

```bash
# 1) Identity
git config user.email "regibluekill@gmail.com"
git config user.name "noela"
# optional global:
# git config --global user.email "regibluekill@gmail.com"
# git config --global user.name "noela"

# 2) Init (skip if already a git repo)
git init
git branch -M main

# 3) Remote
git remote add origin git@github.com:kreggitm1313/noela-stack.git
# or if origin exists:
# git remote set-url origin git@github.com:kreggitm1313/noela-stack.git

# 4) First commit
git add .
git status
git commit -m "feat: noela-stack Telegram Mini App arena MVP"

# 5) Push
git push -u origin main
```

### Helper script

```bash
chmod +x scripts/setup-git.sh
./scripts/setup-git.sh
# then commit + push as above
```

### SSH key setup (recommended)

```bash
ssh-keygen -t ed25519 -C "regibluekill@gmail.com"
# add ~/.ssh/id_ed25519.pub at https://github.com/settings/keys
ssh -T git@github.com
```

> **Jangan** menyimpan GitHub PAT di file repo, README, atau script.  
> Jika PAT pernah ter-expose di chat/log, **revoke segera** di GitHub → Settings → Developer settings → Personal access tokens.

---

## License

MIT — build your arena.
