"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { LayoutDashboard, FolderSearch, MessageSquare, Settings, Shield, FileSearch, Clock, Users, AlertTriangle, FileText, Activity } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";

const mainNav = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/chat", label: "Chat", icon: MessageSquare },
  { to: "/cases", label: "Cases", icon: FolderSearch },
];

const caseNav = [
  { to: "evidence", label: "Evidence", icon: FileSearch }, { to: "timeline", label: "Timeline", icon: Clock },
  { to: "witnesses", label: "Witnesses", icon: Users }, { to: "contradictions", label: "Contradictions", icon: AlertTriangle },
  { to: "report", label: "Report", icon: FileText },
  { to: "agent-activity", label: "Agent Activity", icon: Activity },
];

export function Sidebar() {
  const pathname = usePathname();
  const caseId = pathname.match(/^\/cases\/([^/]+)/)?.[1];
  return (
    <aside className="w-64 bg-sidebar border-r border-sidebar-border flex flex-col flex-shrink-0">
      <div className="flex items-center gap-3 px-6 py-5 border-b border-sidebar-border">
        <Shield className="w-8 h-8 text-primary" />
        <div><h1 className="text-sm font-bold text-sidebar-foreground leading-tight">AI Crime</h1><p className="text-xs text-muted-foreground">Investigation Assistant</p></div>
      </div>
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        <p className="px-3 text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2">Main</p>
        {mainNav.map(({ to, label, icon: Icon }) => (
          <Link key={to} href={to}>
            <Button variant={pathname === to ? "default" : "ghost"} className="w-full justify-start gap-3 h-9 px-3"><Icon className="w-4 h-4" />{label}</Button>
          </Link>
        ))}
        {caseId && (
          <>
            <Separator className="my-3" />
            <p className="px-3 text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2">Case</p>
            {caseNav.map(({ to, label, icon: Icon }) => (
              <Link key={to} href={`/cases/${caseId}/${to}`}>
                <Button variant={pathname === `/cases/${caseId}/${to}` ? "default" : "ghost"} className="w-full justify-start gap-3 h-9 px-3"><Icon className="w-4 h-4" />{label}</Button>
              </Link>
            ))}
          </>
        )}
      </nav>
      <div className="px-3 py-4 border-t border-sidebar-border">
        <Link href="/settings">
          <Button variant={pathname === "/settings" ? "default" : "ghost"} className="w-full justify-start gap-3 h-9 px-3"><Settings className="w-4 h-4" />Settings</Button>
        </Link>
      </div>
    </aside>
  );
}
