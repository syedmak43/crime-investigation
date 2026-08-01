"use client";
import { useState, useRef, useEffect } from "react";
import Link from "next/link";
import { Send, Bot, User, Plus, PanelRightClose, FolderOpen } from "lucide-react";
import { useQueryClient } from "@tanstack/react-query";
import { chatService } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import type { ChatCase, ChatMessage, ChatSummary } from "@/lib/types";

function formatMessage(text: string): string {
  return text.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/\n/g, "<br />");
}

const WELCOME_MESSAGE = "Hello! I'm your AI crime investigation assistant. Tell me about a case, paste a case file, or type a command like **timeline**, **suspects**, **witnesses**, **evidence**, **contradictions**, or **report**.";

export default function ChatPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([{ id: "0", role: "assistant", content: WELCOME_MESSAGE }]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [summary, setSummary] = useState<ChatSummary | null>(null);
  const [caseInfo, setCaseInfo] = useState<ChatCase | null>(null);
  const [showSummary, setShowSummary] = useState(true);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const queryClient = useQueryClient();

  useEffect(() => { messagesEndRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages]);

  const newCase = async () => {
    setMessages([{ id: Date.now().toString(), role: "assistant", content: WELCOME_MESSAGE }]);
    setSummary(null);
    setCaseInfo(null);
    try { await chatService.send("reset"); } catch { /* backend may be offline; local reset still applies */ }
    queryClient.invalidateQueries({ queryKey: ["cases"] });
    queryClient.invalidateQueries({ queryKey: ["stats"] });
  };

  const sendMessage = async () => {
    const text = input.trim();
    if (!text || loading) return;
    setInput("");
    setMessages((prev) => [...prev, { id: Date.now().toString(), role: "user", content: text }]);
    setLoading(true);
    try {
      const res = await chatService.send(text);
      setMessages((prev) => [...prev, { id: (Date.now() + 1).toString(), role: "assistant", content: res.data.reply }]);
      if (res.data.case) setCaseInfo(res.data.case);
      if (res.data.summary?.suspects?.length || res.data.summary?.witnesses?.length) setSummary(res.data.summary);
      if (res.data.case) {
        queryClient.invalidateQueries({ queryKey: ["cases"] });
        queryClient.invalidateQueries({ queryKey: ["stats"] });
      }
    } catch { setMessages((prev) => [...prev, { id: (Date.now() + 1).toString(), role: "assistant", content: "Error: Could not reach the investigation assistant." }]); }
    finally { setLoading(false); }
  };

  return (
    <div className="flex h-[calc(100%+3rem)] gap-0 -mx-6 -mt-6 -mb-6">
      <div className="flex-1 flex flex-col min-w-0">
        <div className="flex items-center justify-between px-4 py-3 border-b border-border bg-muted/50 shrink-0">
          <div className="flex items-center gap-3">
            <h2 className="text-sm font-semibold text-foreground">Investigation Chat</h2>
            <Button variant="ghost" size="icon" onClick={() => setShowSummary(!showSummary)}><PanelRightClose className="w-4 h-4" /></Button>
          </div>
          <div className="flex items-center gap-2">
            {caseInfo && (
              <Link href={`/cases/${caseInfo.id}`}><Button variant="outline" size="sm" className="gap-1.5"><FolderOpen className="w-3.5 h-3.5" /><span className="font-mono">{caseInfo.case_number}</span></Button></Link>
            )}
            <Button variant="ghost" size="sm" onClick={newCase} className="gap-1.5"><Plus className="w-3.5 h-3.5" />New Case</Button>
          </div>
        </div>
        {caseInfo && (
          <div className="px-4 py-2 border-b border-border bg-primary/5 flex items-center justify-between shrink-0">
            <p className="text-xs text-muted-foreground"><span className="font-mono text-primary font-medium">{caseInfo.case_number}</span><span className="text-border mx-1.5">|</span>{caseInfo.title}</p>
            <Link href={`/cases/${caseInfo.id}`} className="text-xs font-medium text-primary hover:underline shrink-0">View full case &rarr;</Link>
          </div>
        )}
        <div className="flex-1 overflow-y-auto px-4 py-4 space-y-4">
          {messages.map((msg) => (
            <div key={msg.id} className={`flex gap-3 ${msg.role === "user" ? "justify-end" : ""}`}>
              {msg.role === "assistant" && <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center shrink-0 mt-0.5"><Bot className="w-4 h-4 text-primary" /></div>}
              <div className={`max-w-[75%] rounded-xl px-4 py-2.5 text-sm leading-relaxed ${msg.role === "user" ? "bg-primary text-primary-foreground rounded-br-md" : "bg-card text-card-foreground rounded-bl-md border border-border"}`}>
                <div dangerouslySetInnerHTML={{ __html: formatMessage(msg.content) }} />
              </div>
              {msg.role === "user" && <div className="w-8 h-8 rounded-full bg-muted flex items-center justify-center shrink-0 mt-0.5"><User className="w-4 h-4 text-muted-foreground" /></div>}
            </div>
          ))}
          {loading && (<div className="flex gap-3"><div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center shrink-0"><Bot className="w-4 h-4 text-primary" /></div><div className="bg-card border border-border rounded-xl rounded-bl-md px-4 py-3"><div className="flex gap-1.5"><div className="w-2 h-2 rounded-full bg-muted-foreground animate-bounce" style={{ animationDelay: "0ms" }} /><div className="w-2 h-2 rounded-full bg-muted-foreground animate-bounce" style={{ animationDelay: "150ms" }} /><div className="w-2 h-2 rounded-full bg-muted-foreground animate-bounce" style={{ animationDelay: "300ms" }} /></div></div></div>)}
          <div ref={messagesEndRef} />
        </div>
        <div className="border-t border-border px-4 py-3 bg-muted/50 shrink-0">
          <div className="flex gap-2">
            <Textarea value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(); } }} placeholder="Type a message..." className="min-h-0 h-10 py-2.5" />
            <Button onClick={sendMessage} disabled={!input.trim() || loading} size="icon" className="self-end"><Send className="w-4 h-4" /></Button>
          </div>
        </div>
      </div>
      {summary && showSummary && (
        <div className="w-72 border-l border-border bg-card/30 overflow-y-auto flex-shrink-0">
          <div className="px-4 py-3 border-b border-border flex items-center justify-between sticky top-0 bg-background/80 backdrop-blur-sm">
            <h3 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">Case Data</h3>
            <Button variant="ghost" size="icon-xs" onClick={() => setShowSummary(false)}><PanelRightClose className="w-3.5 h-3.5" /></Button>
          </div>
          {summary.suspects?.length > 0 && (<div className="px-4 py-3 border-b border-border/50"><h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2">Suspects ({summary.suspects.length})</h4>{summary.suspects.map((s, i) => (<div key={i} className="flex items-center gap-2"><span className="w-1.5 h-1.5 rounded-full bg-destructive shrink-0" /><span className="text-sm text-foreground">{s.name}</span></div>))}</div>)}
          {summary.witnesses?.length > 0 && (<div className="px-4 py-3 border-b border-border/50"><h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2">Witnesses ({summary.witnesses.length})</h4>{summary.witnesses.map((w, i) => (<div key={i} className="flex items-center gap-2"><span className="w-1.5 h-1.5 rounded-full bg-yellow-400 shrink-0" /><span className="text-sm text-foreground">{w.name}</span></div>))}</div>)}
          {summary.timeline?.length > 0 && (<div className="px-4 py-3 border-b border-border/50"><h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2">Timeline</h4>{summary.timeline.map((t, i) => (<div key={i} className="text-xs text-muted-foreground"><span className="text-primary font-mono font-medium">{t.timestamp}</span><span className="text-border mx-1">—</span>{t.description.slice(0, 60)}</div>))}</div>)}
          {summary.evidence?.length > 0 && (<div className="px-4 py-3 border-b border-border/50"><h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2">Evidence ({summary.evidence.length})</h4>{summary.evidence.map((e, i) => (<div key={i} className="flex items-center gap-2"><span className="w-1.5 h-1.5 rounded-full bg-blue-400 shrink-0" /><span className="text-sm text-foreground">{e.title}</span></div>))}</div>)}
          {summary.contradictions?.length > 0 && (<div className="px-4 py-3"><h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2">Contradictions</h4>{summary.contradictions.map((c, i) => (<div key={i} className="text-xs text-muted-foreground"><span className={`font-semibold ${c.severity === "high" ? "text-destructive" : "text-yellow-400"}`}>[{c.severity.toUpperCase()}]</span> {c.type.replace(/_/g, " ")}</div>))}</div>)}
        </div>
      )}
    </div>
  );
}
