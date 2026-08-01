"use client";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { evidenceService } from "@/lib/api";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import type { Evidence } from "@/lib/types";

export default function EvidencePage() {
  const { id } = useParams<{ id: string }>();
  const { data, isLoading } = useQuery({ queryKey: ["evidence", id], queryFn: () => evidenceService.list(id!).then((r) => r.data as Evidence[]), enabled: !!id });
  if (isLoading) return <Skeleton className="w-full h-32 mt-8" />;
  return (<div className="space-y-4"><h1 className="text-xl font-bold text-foreground">Evidence</h1>{!data?.length ? <Card><CardContent className="flex flex-col items-center justify-center py-16 text-center"><p className="text-sm font-medium text-muted-foreground">No evidence recorded</p></CardContent></Card> : (<div className="grid gap-3">{data.map((e: Evidence) => (<Card key={e.id}><CardContent className="p-5"><p className="text-sm text-foreground">{e.title}</p><p className="text-xs text-muted-foreground mt-1">{e.description}</p></CardContent></Card>))}</div>)}</div>);
}
