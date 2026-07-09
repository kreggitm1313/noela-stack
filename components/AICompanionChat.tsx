"use client";

import { useState, useRef, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Bot, Send, Loader2, Sparkles } from "lucide-react";

type Msg = { role: "user" | "assistant"; content: string };

const QUICK = [
  "Tips zone rotation?",
  "Kapan harus fight vs disengage?",
  "Cara claim reward gasless?",
];

export function AICompanionChat() {
  const [messages, setMessages] = useState<Msg[]>([
    {
      role: "assistant",
      content:
        "Hai, aku NOELA ⚔️ Companion arena kamu. Tanya soal zone, positioning, bot AI, atau claim reward. Siap multi-agent nanti!",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function send(text: string) {
    const content = text.trim();
    if (!content || loading) return;

    const next: Msg[] = [...messages, { role: "user", content }];
    setMessages(next);
    setInput("");
    setLoading(true);

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          messages: next.map((m) => ({ role: m.role, content: m.content })),
        }),
      });
      const data = (await res.json()) as { reply?: string; error?: string };
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: data.reply || data.error || "NOELA tidak merespon.",
        },
      ]);
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "Network error — coba lagi." },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card className="border-purple-500/20 bg-gradient-to-br from-card/80 to-card/40 backdrop-blur shadow-glow-purple">
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-base">
          <div className="flex h-5 w-5 items-center justify-center rounded-full bg-purple-500/30 text-purple-300">
            <Bot className="h-3.5 w-3.5" />
          </div>
          NOELA Companion
          <Sparkles className="h-4 w-4 text-amber-400 animate-pulse" />
        </CardTitle>
        <CardDescription className="text-xs">
          Grok-powered strategy tips · multi-agent ready
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        <ScrollArea className="h-56 rounded-lg border border-border/50 bg-background/30 p-3">
          <div className="flex flex-col gap-3">
            {messages.map((m, i) => (
              <div
                key={i}
                className={`max-w-[90%] rounded-lg px-4 py-2.5 text-sm leading-relaxed animate-fadeIn ${
                  m.role === "user"
                    ? "ml-auto bg-gradient-to-r from-cyan-500/30 to-cyan-500/20 text-cyan-50 border border-cyan-500/20"
                    : "mr-auto bg-gradient-to-r from-purple-500/20 to-purple-500/10 text-foreground border border-purple-500/20"
                }`}
              >
                {m.content}
              </div>
            ))}
            {loading && (
              <div className="mr-auto flex items-center gap-2 text-xs text-muted-foreground animate-slideUp">
                <Loader2 className="h-3 w-3 animate-spin text-purple-400" /> NOELA thinking…
              </div>
            )}
            <div ref={bottomRef} />
          </div>
        </ScrollArea>

        <div className="flex flex-wrap gap-2">
          {QUICK.map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => send(q)}
              className="rounded-full border border-purple-500/30 bg-purple-500/10 px-3 py-1.5 text-xs text-muted-foreground hover:border-purple-400/60 hover:bg-purple-500/20 hover:text-purple-100 transition-all duration-200 hover:scale-105 active:scale-95"
            >
              {q}
            </button>
          ))}
        </div>

        <form
          className="flex gap-2 pt-1"
          onSubmit={(e) => {
            e.preventDefault();
            send(input);
          }}
        >
          <Input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Tanya NOELA…"
            disabled={loading}
            className="text-sm"
          />
          <Button type="submit" size="icon" variant="arena" disabled={loading || !input.trim()}>
            {loading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Send className="h-4 w-4" />
            )}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
