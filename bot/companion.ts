/**
 * Shared companion logic for the Telegram bot worker.
 * Mirrors lib/grok fallback so the bot can run without Next.js.
 */

export async function companionReply(userText: string): Promise<string> {
  const apiKey = process.env.XAI_API_KEY;
  const baseUrl = process.env.XAI_BASE_URL || "https://api.x.ai/v1";
  const model = process.env.XAI_MODEL || "grok-3-mini";

  if (apiKey) {
    try {
      const res = await fetch(`${baseUrl}/chat/completions`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${apiKey}`,
        },
        body: JSON.stringify({
          model,
          messages: [
            {
              role: "system",
              content:
                "You are NOELA, Telegram companion for a Base-chain battle arena Mini App with shrinking zone. Short tactical tips. Indonesian if user uses Indonesian.",
            },
            { role: "user", content: userText },
          ],
          max_tokens: 300,
        }),
      });
      if (res.ok) {
        const data = (await res.json()) as {
          choices?: { message?: { content?: string } }[];
        };
        const text = data.choices?.[0]?.message?.content?.trim();
        if (text) return text;
      }
    } catch {
      // fall through
    }
  }

  const lower = userText.toLowerCase();
  if (lower.includes("zone") || lower.includes("zona")) {
    return "Zona susut tiap 30 detik. Rotate early, jangan stuck di edge saat storm.";
  }
  return (
    "NOELA online. Tanya tips zone / duel / claim reward. " +
    "Set XAI_API_KEY untuk jawaban Grok penuh. Ketik /arena untuk buka Mini App."
  );
}
