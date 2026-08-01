"use client";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { investigationService } from "@/lib/api";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

export default function ReportPage() {
  const { id } = useParams<{ id: string }>();
  const { data, isLoading } = useQuery({ queryKey: ["report", id], queryFn: () => investigationService.latestReport(id!).then((r) => r.data), enabled: !!id });
  if (isLoading) return <Skeleton className="w-full h-48 mt-8" />;
  const report = data as { executive_summary?: string; confidence_score?: number } | null;
  return (<div className="space-y-4"><h1 className="text-xl font-bold text-foreground">Report</h1>{!report ? <Card><CardContent className="flex flex-col items-center justify-center py-16 text-center"><p className="text-sm font-medium text-muted-foreground">No report generated yet</p></CardContent></Card> : <Card><CardContent className="p-5"><p className="text-sm text-muted-foreground whitespace-pre-wrap">{report.executive_summary || "No summary available."}</p></CardContent></Card>}</div>);
}
