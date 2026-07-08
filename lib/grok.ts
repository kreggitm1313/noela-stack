/**
 * Grok / xAI API client (OpenAI-compatible chat completions).
 * Server-side only — keep XAI_API_KEY secret.
 */

export type ChatMessage = {
  role: "system" | "user" | "assistant";
  content: string;
};

const SYSTEM_PROMPT = `You are NOELA, the AI companion for a Telegram Mini App battle arena on Base chain.
The game is a top-down PUBG-inspired arena: a shrinking safe zone every 30 seconds, AI enemy bots, movement + shooting.
Your job:
- Give short, actionable strategy tips (zone rotation, positioning, when to fight/disengage).
- Explain gasless wallet / claim reward steps simply when asked.
- Stay hype but clear. Prefer Indonesian if the user writes in Indonesian; otherwise English.
- Keep replies under ~120 words unless the user asks for detail.
- You may mention future multi-agent roles (scout, strategist, hype) but act as a single companion for now.
Never invent fake transaction hashes or on-chain balances.`;

export async function chatWithGrok(
  messages: ChatMessage[],
  options?: { model?: string }
): Promise<string> {
  const apiKey = process.env.XAI_API_KEY;
  const baseUrl = process.env.XAI_BASE_URL || "https://api.x.ai/v1";
  const model = options?.model || process.env.XAI_MODEL || "grok-3-mini";

  if (!apiKey) {
    return fallbackReply(messages);
  }

  const res = await fetch(`${baseUrl}/chat/completions`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${apiKey}`,
    },
    body: JSON.stringify({
      model,
      messages: [{ role: "system", content: SYSTEM_PROMPT }, ...messages],
      temperature: 0.7,
      max_tokens: 400,
    }),
  });

  if (!res.ok) {
    const text = await res.text().catch(() => "");
    console.error("Grok API error", res.status, text);
    return fallbackReply(messages);
  }

  const data = (await res.json()) as {
    choices?: { message?: { content?: string } }[];
  };
  return (
    data.choices?.[0]?.message?.content?.trim() ||
    "NOELA offline — coba lagi sebentar."
  );
}

function fallbackReply(messages: ChatMessage[]): string {
  const last = messages.filter((m) => m.role === "user").pop()?.content || "";
  const lower = last.toLowerCase();

  if (lower.includes("zone") || lower.includes("zona") || lower.includes("circle")) {
    return (
      "Zona aman menyusut tiap ~30 detik. Jangan nge-camp di edge terlalu lama — " +
      "rotate lebih awal, gunakan cover, dan duel di dalam circle. Edge storm damage tinggi."
    );
  }
  if (lower.includes("claim") || lower.includes("reward") || lower.includes("hadiah")) {
    return (
      "Setelah menang, tekan Claim Reward. Transaksi gasless lewat smart wallet (Account Abstraction) " +
      "di Base — kamu tidak perlu ETH untuk gas jika sponsor aktif."
    );
  }
  if (lower.includes("bot") || lower.includes("enemy") || lower.includes("musuh")) {
    return (
      "AI bot agak agresif di mid-game. Strafe sambil shoot, jaga jarak, dan jangan 1v2 di open field. " +
      "Knock satu dulu, baru reset di safe zone."
    );
  }

  return (
    "Aku NOELA — companion arena kamu. Tanya soal zone, positioning, claim reward, atau meta duel. " +
    "(Set XAI_API_KEY di .env untuk jawaban Grok full-power.)"
  );
}

export { SYSTEM_PROMPT };
