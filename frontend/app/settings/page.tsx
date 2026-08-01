"use client";
import { useQuery } from "@tanstack/react-query";
import { settingsService } from "@/lib/api";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import type { AppSettings } from "@/lib/types";

export default function SettingsPage() {
  const { data, isLoading } = useQuery({ queryKey: ["settings"], queryFn: () => settingsService.get().then((r) => r.data as AppSettings) });
  return (
    <div className="max-w-2xl space-y-6">
      <div><h1 className="text-2xl font-bold text-foreground">Settings</h1><p className="text-sm text-muted-foreground mt-1">System configuration</p></div>
      <Card><CardContent className="p-5">
        {isLoading || !data ? <Skeleton className="w-64 h-5" /> : (
          <p className="text-sm text-muted-foreground">Currently using <strong className="text-foreground">{data.llm_provider}</strong> with model <code className="text-xs bg-muted px-1.5 py-0.5 rounded text-primary">{data.llm_model}</code></p>
        )}
      </CardContent></Card>
    </div>
  );
}
