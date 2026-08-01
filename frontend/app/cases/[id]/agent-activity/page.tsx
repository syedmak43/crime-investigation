"use client";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { investigationService } from "@/lib/api";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import type { AgentLog } from "@/lib/types";

export default function AgentActivityPage() {
  const { id } = useParams<{ id: string }>();
  const { data, isLoading } = useQuery({ queryKey: ["agent-logs", id], queryFn: () => investigationService.agentLogs(id!).then((r) => r.data as AgentLog[]), enabled: !!id });
  if (isLoading) return <Skeleton className="w-full h-32 mt-8" />;
  return (<div className="space-y-4"><h1 className="text-xl font-bold text-foreground">Agent Activity</h1>{!data?.length ? <Card><CardContent className="flex flex-col items-center justify-center py-16 text-center"><p className="text-sm font-medium text-muted-foreground">No agent activity recorded</p></CardContent></Card> : (<div className="space-y-2">{data.map((log) => (<Card key={log.id}><CardContent className="flex items-center justify-between p-5"><span className="text-sm font-medium text-foreground">{log.agent_name}</span><Badge variant={log.status === "completed" ? "default" : log.status === "failed" ? "destructive" : "secondary"}>{log.status}</Badge></CardContent></Card>))}</div>)}</div>);
}
