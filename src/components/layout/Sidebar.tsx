"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";
import {
  LayoutDashboard,
  Calendar,
  Target,
  Brain,
  Settings,
  LogOut,
  Sparkles,
} from "lucide-react";

import { useQuery } from "@tanstack/react-query";
import { queries } from "@/lib/api";

const navItems = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/meetings", label: "Meetings", icon: Calendar },
  { href: "/decisions", label: "Decisions", icon: Target },
  { href: "/intelligence", label: "Intelligence", icon: Brain },
  { href: "/settings", label: "Settings", icon: Settings },
];

export default function Sidebar() {
  const pathname = usePathname();
  const { data: org } = useQuery({
    queryKey: ["org"],
    queryFn: queries.getOrg,
  });

  return (
    <aside className="fixed left-0 top-0 h-screen w-[240px] bg-surface-container-low/80 backdrop-blur-xl border-r border-white/[0.06] flex flex-col z-50">
      {/* Logo */}
      <div className="p-6 pb-4">
        <Link href="/dashboard" className="flex items-center gap-3 group">
          <div className="w-9 h-9 rounded-lg bg-gradient-primary flex items-center justify-center shadow-glow">
            <Sparkles className="w-5 h-5 text-white" />
          </div>
          <div>
            <span className="text-lg font-bold text-white tracking-tight">Quorum</span>
            <span className="block text-[10px] text-on-surface-muted uppercase tracking-[0.15em]">Intelligence</span>
          </div>
        </Link>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        {navItems.map((item) => {
          const isActive = pathname?.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                isActive ? "nav-item-active" : "nav-item"
              )}
            >
              <item.icon className={cn("w-5 h-5", isActive && "text-primary-light")} />
              <span className="text-sm font-medium">{item.label}</span>
            </Link>
          );
        })}
      </nav>

      {/* Org Info & Logout */}
      <div className="p-4 border-t border-white/[0.06] flex flex-col gap-3">
        <div className="flex items-center gap-3 px-2">
          <div className="w-8 h-8 rounded-lg bg-primary/20 flex items-center justify-center text-primary-light text-sm font-bold uppercase">
            {org?.name?.substring(0, 1) || "Q"}
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-white truncate">{org?.name || "Loading..."}</p>
            <p className="text-xs text-on-surface-muted capitalize">{org?.plan || "Starter"} Plan</p>
          </div>
        </div>
        <button 
          onClick={() => {
            localStorage.removeItem("auth_token");
            window.location.href = "/login";
          }}
          className="flex items-center gap-3 px-2 py-2 mt-2 w-full text-sm font-medium text-on-surface-muted hover:text-danger hover:bg-white/[0.04] rounded-lg transition-colors"
        >
          <LogOut className="w-4 h-4" />
          <span>Sign Out</span>
        </button>
      </div>
    </aside>
  );
}
