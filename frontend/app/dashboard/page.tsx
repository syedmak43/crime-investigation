"use client";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { FolderSearch, FileText, Clock, AlertTriangle, Activity, ArrowRight } from "lucide-react";
import { caseService, statsService } from "@/lib/api";
import { Card, CardHeader, CardContent, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import type { Case, Stats } from "@/lib/types";

export default function Dashboard() {
  const { data: cases, isLoading } = useQuery({ queryKey: ["cases"], queryFn: () => caseService.list().then((r) => r.data as Case[]) });
  const { data: stats } = useQuery({ queryKey: ["stats"], queryFn: () => statsService.get().then((r) => r.data as Stats) });
  const activeCases = cases?.filter((c: Case) => c.status === "active" || c.status === "open") ?? [];
  if (isLoading) return <div className="flex items-center justify-center h-64"><Skeleton className="w-full h-32" /></div>;
  return (
    <div className="space-y-6">
      <div><h1 className="text-2xl font-bold text-foreground">Dashboard</h1><p className="text-sm text-muted-foreground mt-1">Overview of all active investigations</p></div>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
        {[
          { label: "Active Cases", value: activeCases.length, icon: FolderSearch },
          { label: "Evidence Items", value: stats?.total_evidence ?? 0, icon: FileText },
          { label: "Timeline Events", value: stats?.total_timeline_events ?? 0, icon: Clock },
          { label: "Contradictions", value: stats?.total_contradictions ?? 0, icon: AlertTriangle },
          { label: "Agent Runs", value: stats?.total_agent_runs ?? 0, icon: Activity },
        ].map(({ label, value, icon: Icon }) => (
          <Card key={label}><CardContent className="flex items-center gap-4 p-5"><div className="p-3 rounded-lg bg-primary/10 text-primary"><Icon className="w-6 h-6" /></div><div><p className="text-2xl font-bold text-foreground">{value}</p><p className="text-xs text-muted-foreground">{label}</p></div></CardContent></Card>
        ))}
      </div>
      <Card><CardHeader className="flex flex-row items-center justify-between"><CardTitle>Active Cases</CardTitle><Link href="/cases"><Button variant="outline" size="sm" className="gap-1"><ArrowRight className="w-3 h-3" />View all</Button></Link></CardHeader><CardContent className="p-0">
        {activeCases.length === 0 ? <div className="p-8 text-center text-sm text-muted-foreground">No active cases</div> : (
          <div className="divide-y divide-border">{activeCases.slice(0, 5).map((c: Case) => (
            <Link key={c.id} href={`/cases/${c.id}`} className="flex items-center justify-between px-5 py-3 hover:bg-muted/50 transition-colors">
              <div className="flex items-center gap-3 min-w-0"><span className="text-xs font-mono text-muted-foreground bg-muted px-1.5 py-0.5 rounded shrink-0">{c.case_number}</span><span className="text-sm text-foreground truncate">{c.title}</span></div>
              <Badge variant={c.status === "active" ? "default" : "secondary"}>{c.status}</Badge>
            </Link>
          ))}</div>
        )}
      </CardContent></Card>
    </div>
  );
}
