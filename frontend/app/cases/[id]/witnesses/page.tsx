"use client";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { witnessService } from "@/lib/api";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import type { Witness } from "@/lib/types";

function credibilityVariant(score: number | null) {
  if (score == null) return "secondary" as const;
  if (score >= 0.7) return "default" as const;
  if (score >= 0.4) return "secondary" as const;
  return "destructive" as const;
}

export default function WitnessesPage() {
  const { id } = useParams<{ id: string }>();
  const { data, isLoading } = useQuery({ queryKey: ["witnesses", id], queryFn: () => witnessService.list(id!).then((r) => r.data as Witness[]), enabled: !!id });
  if (isLoading) return <Skeleton className="w-full h-32 mt-8" />;
  return (<div className="space-y-4">
    <h1 className="text-xl font-bold text-foreground">Witnesses</h1>
    {!data?.length ? <Card><CardContent className="flex flex-col items-center justify-center py-16 text-center"><p className="text-sm font-medium text-muted-foreground">No witnesses recorded</p></CardContent></Card> : (
      <div className="grid gap-3">{data.map((w: Witness) => (
        <Card key={w.id}><CardContent className="p-5">
          <div className="flex items-center justify-between gap-2 mb-1">
            <div className="flex items-center gap-2"><span className="text-sm font-medium text-foreground">{w.name}</span>{w.age != null && <span className="text-xs text-muted-foreground">{w.age}</span>}</div>
            <Badge variant={credibilityVariant(w.credibility_score)}>{w.credibility_score != null ? `Credibility ${Math.round(w.credibility_score * 100)}%` : "No score"}</Badge>
          </div>
          <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground mb-1">
            {w.occupation && <span>{w.occupation}</span>}
            {w.relationship_to_case && <span className="text-primary">{w.relationship_to_case}</span>}
          </div>
          {w.notes && <p className="text-xs text-muted-foreground mt-1">{w.notes}</p>}
        </CardContent></Card>
      ))}</div>
    )}
  </div>);
}
