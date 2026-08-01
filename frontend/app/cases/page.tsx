"use client";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { caseService } from "@/lib/api";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import type { Case } from "@/lib/types";

export default function CasesPage() {
  const { data: cases, isLoading } = useQuery({ queryKey: ["cases"], queryFn: () => caseService.list().then((r) => r.data as Case[]) });
  if (isLoading) return <div className="flex items-center justify-center h-64"><Skeleton className="w-full h-32" /></div>;
  return (
    <div className="space-y-6">
      <div><h1 className="text-2xl font-bold text-foreground">Cases</h1><p className="text-sm text-muted-foreground mt-1">All investigations</p></div>
      {!cases?.length ? (
        <Card><CardContent className="flex flex-col items-center justify-center py-16 text-center"><p className="text-sm font-medium text-muted-foreground">No cases yet</p><p className="text-xs text-muted-foreground mt-1">Create a new case to get started or paste a case file into the Chat page.</p></CardContent></Card>
      ) : (
        <div className="grid gap-4">{cases.map((c: Case) => (<Link key={c.id} href={`/cases/${c.id}`}><Card className="hover:ring-primary/50 transition-all"><CardContent className="flex items-center justify-between p-5"><div className="flex items-center gap-3"><span className="text-xs font-mono text-muted-foreground bg-muted px-1.5 py-0.5 rounded">{c.case_number}</span><span className="text-sm font-medium text-foreground">{c.title}</span></div><Badge variant={c.status === "active" ? "default" : "secondary"}>{c.status}</Badge></CardContent></Card></Link>))}</div>
      )}
    </div>
  );
}
