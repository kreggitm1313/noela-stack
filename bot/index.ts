/**
 * NOELA Telegram companion bot (optional long-polling worker).
 * Mini App primary UX lives in Next.js; this bot opens the app + answers tips.
 *
 * Run: npm run bot:dev
 * Requires: TELEGRAM_BOT_TOKEN, optional XAI_API_KEY
 */

import { companionReply } from "./companion";

const TOKEN = process.env.TELEGRAM_BOT_TOKEN;
const APP_URL = process.env.NEXT_PUBLIC_APP_URL || "https://your-app.vercel.app";

if (!TOKEN) {
  console.error("Set TELEGRAM_BOT_TOKEN in env");
  process.exit(1);
}

const API = `https://api.telegram.org/bot${TOKEN}`;

type Update = {
  update_id: number;
  message?: {
    chat: { id: number };
    text?: string;
    from?: { first_name?: string };
  };
};

async function tg(method: string, body: Record<string, unknown>) {
  const res = await fetch(`${API}/${method}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return res.json();
}

async function handleMessage(chatId: number, text: string, name?: string) {
  if (text.startsWith("/start") || text.startsWith("/arena")) {
    await tg("sendMessage", {
      chat_id: chatId,
      text:
        `Welcome ${name || "fighter"} to NOELA Arena ⚔️\n` +
        `Open the Mini App, login gasless, enter the shrinking zone.`,
      reply_markup: {
        inline_keyboard: [
          [{ text: "🎮 Open Arena", web_app: { url: APP_URL } }],
        ],
      },
    });
    return;
  }

  const reply = await companionReply(text);
  await tg("sendMessage", {
    chat_id: chatId,
    text: reply,
  });
}

async function poll() {
  let offset = 0;
  console.log("NOELA bot polling…");

  for (;;) {
    try {
      const data = (await tg("getUpdates", {
        offset,
        timeout: 30,
      })) as { ok: boolean; result?: Update[] };

      if (data.ok && data.result) {
        for (const u of data.result) {
          offset = u.update_id + 1;
          const msg = u.message;
          if (msg?.text) {
            await handleMessage(msg.chat.id, msg.text, msg.from?.first_name);
          }
        }
      }
    } catch (e) {
      console.error("poll error", e);
      await new Promise((r) => setTimeout(r, 2000));
    }
  }
}

poll();
