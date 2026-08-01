"use client";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { timelineService } from "@/lib/api";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import type { TimelineEvent } from "@/lib/types";

export default function TimelinePage() {
  const { id } = useParams<{ id: string }>();
  const { data, isLoading } = useQuery({ queryKey: ["timeline", id], queryFn: () => timelineService.list(id!).then((r) => r.data as TimelineEvent[]), enabled: !!id });
  if (isLoading) return <Skeleton className="w-full h-32 mt-8" />;
  return (<div className="space-y-4"><h1 className="text-xl font-bold text-foreground">Timeline</h1>{!data?.length ? <Card><CardContent className="flex flex-col items-center justify-center py-16 text-center"><p className="text-sm font-medium text-muted-foreground">No timeline events</p></CardContent></Card> : (<div className="space-y-2">{data.map((e: TimelineEvent) => (<Card key={e.id}><CardContent className="flex gap-3 p-5"><span className="text-xs font-mono text-primary shrink-0 mt-0.5">{e.timestamp}</span><span className="text-sm text-foreground">{e.description}</span></CardContent></Card>))}</div>)}</div>);
}
