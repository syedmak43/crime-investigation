"use client";
import { usePathname } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { caseService } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";

export function Header() {
  const pathname = usePathname();
  const caseId = pathname.match(/^\/cases\/([^/]+)/)?.[1];
  const { data: caseData, isLoading } = useQuery({ queryKey: ["case", caseId], queryFn: () => caseService.get(caseId!).then((r) => r.data), enabled: !!caseId });
  return (
    <header className="h-14 border-b border-border bg-background/80 backdrop-blur-sm flex items-center justify-between px-6 flex-shrink-0">
      <div className="flex items-center gap-3">
        {caseData ? (<><span className="text-xs font-mono text-muted-foreground bg-muted px-2 py-0.5 rounded">{caseData.case_number}</span><span className="text-sm font-medium text-foreground truncate max-w-md">{caseData.title}</span><Badge variant={caseData.status === "active" ? "default" : "secondary"}>{caseData.status}</Badge></>) : (<span className="text-sm font-medium text-muted-foreground">{caseId ? isLoading ? <Skeleton className="w-32 h-4" /> : "Loading..." : "Dashboard"}</span>)}
      </div>
      <div className="flex items-center gap-3"><div className="flex items-center gap-2 text-xs text-muted-foreground"><span className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />System Online</div></div>
    </header>
  );
}
