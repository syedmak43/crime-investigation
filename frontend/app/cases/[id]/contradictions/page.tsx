"use client";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { investigationService } from "@/lib/api";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import type { Contradiction } from "@/lib/types";

export default function ContradictionsPage() {
  const { id } = useParams<{ id: string }>();
  const { data, isLoading } = useQuery({ queryKey: ["contradictions", id], queryFn: () => investigationService.contradictions(id!).then((r) => r.data as Contradiction[]), enabled: !!id });
  if (isLoading) return <Skeleton className="w-full h-32 mt-8" />;
  return (<div className="space-y-4"><h1 className="text-xl font-bold text-foreground">Contradictions</h1>{!data?.length ? <Card><CardContent className="flex flex-col items-center justify-center py-16 text-center"><p className="text-sm font-medium text-muted-foreground">No contradictions found</p></CardContent></Card> : (<div className="grid gap-3">{data.map((c) => (<Card key={c.id}><CardContent className="p-5"><div className="flex items-center gap-2 mb-1"><Badge variant={c.severity === "high" ? "destructive" : c.severity === "medium" ? "default" : "secondary"}>{c.severity}</Badge><span className="text-sm font-medium text-foreground">{c.type}</span></div><p className="text-sm text-muted-foreground">{c.explanation || c.description}</p></CardContent></Card>))}</div>)}</div>);
}
