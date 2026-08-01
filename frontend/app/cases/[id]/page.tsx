"use client";
import { useQuery } from "@tanstack/react-query";
import { useParams } from "next/navigation";
import Link from "next/link";
import { FileSearch, Clock, Users, AlertTriangle, FileText, Activity } from "lucide-react";
import { caseService } from "@/lib/api";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";

const tabs = [
  { id: "evidence", label: "Evidence", icon: FileSearch }, { id: "timeline", label: "Timeline", icon: Clock },
  { id: "witnesses", label: "Witnesses", icon: Users }, { id: "contradictions", label: "Contradictions", icon: AlertTriangle },
  { id: "report", label: "Report", icon: FileText },
  { id: "agent-activity", label: "Agent Activity", icon: Activity },
];

export default function CaseDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { data: caseData, isLoading } = useQuery({ queryKey: ["case", id], queryFn: () => caseService.get(id).then((r) => r.data) });
  if (isLoading) return <div className="flex items-center justify-center h-64"><Skeleton className="w-full h-48" /></div>;
  if (!caseData) return <div className="text-muted-foreground text-sm">Case not found</div>;
  return (
    <div className="space-y-6">
      <div><div className="flex items-center gap-3"><h1 className="text-2xl font-bold text-foreground">{caseData.title}</h1><Badge variant={caseData.status === "active" ? "default" : "secondary"}>{caseData.status}</Badge></div><p className="text-sm text-muted-foreground mt-1"><span className="font-mono text-xs bg-muted px-1.5 py-0.5 rounded mr-2">{caseData.case_number}</span>{caseData.location}</p></div>
      <Card><CardContent className="p-5"><p className="text-sm text-muted-foreground">{caseData.description || "No description"}</p></CardContent></Card>
      <div><h2 className="text-sm font-semibold text-foreground mb-3">Investigation Sections</h2><div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">{tabs.map(({ id: tabId, label, icon: Icon }) => (<Link key={tabId} href={`/cases/${id}/${tabId}`}><Card className="hover:ring-primary/50 transition-all"><CardContent className="flex items-center gap-3 p-5"><div className="p-2 bg-muted rounded-lg"><Icon className="w-4 h-4 text-primary" /></div><span className="text-sm font-medium text-foreground">{label}</span></CardContent></Card></Link>))}</div></div>
    </div>
  );
}
