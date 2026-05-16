"use client";

import { useEffect, useState } from "react";
import { Bell, Search, ChevronDown, LogOut, User as UserIcon, Settings } from "lucide-react";
import { useRouter } from "next/navigation";

import { useMutation, useQuery } from "@tanstack/react-query";
import { queries, mutations, Notification } from "@/lib/api";

export default function TopBar() {
  const [userName, setUserName] = useState("Alex");
  const [showUserMenu, setShowUserMenu] = useState(false);
  const [showNotifications, setShowNotifications] = useState(false);
  const router = useRouter();

  const { data: notisData, refetch: refetchNotis } = useQuery({
    queryKey: ["notifications"],
    queryFn: () => queries.getNotifications({ unread_only: false }),
    refetchInterval: 30000, // Poll every 30s
  });

  const markReadMutation = useMutation({
    mutationFn: mutations.markNotificationRead,
    onSuccess: () => refetchNotis(),
  });

  useEffect(() => {
    const userStr = localStorage.getItem("user");
    if (userStr) {
      try {
        const user = JSON.parse(userStr);
        if (user.name) setUserName(user.name);
      } catch {}
    }
  }, []);

  const handleSignOut = () => {
    localStorage.removeItem("auth_token");
    localStorage.removeItem("user");
    router.push("/login");
  };

  const notifications = notisData?.data || [];
  const unreadCount = notisData?.unread_count || 0;

  return (
    <header className="h-16 border-b border-white/[0.06] bg-surface/80 backdrop-blur-xl flex items-center justify-between px-8 sticky top-0 z-40">
      <div>
        <h2 className="text-lg font-semibold text-white">Welcome back, {userName}</h2>
      </div>

      <div className="flex items-center gap-4">
        {/* Search */}
        <div className="relative hidden md:block">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-on-surface-muted" />
          <input
            type="text"
            placeholder="Search meetings, decisions..."
            className="w-72 pl-10 pr-4 py-2 rounded-lg bg-white/[0.04] border border-white/[0.08] text-sm text-white placeholder:text-on-surface-muted focus:outline-none focus:border-secondary/30 transition-all"
          />
        </div>

        {/* Notifications */}
        <div className="relative">
          <button 
            onClick={() => setShowNotifications(!showNotifications)}
            className="relative p-2 rounded-lg hover:bg-white/[0.04] transition-colors"
          >
            <Bell className="w-5 h-5 text-on-surface-muted" />
            {unreadCount > 0 && (
              <span className="absolute -top-0.5 -right-0.5 w-4 h-4 bg-danger rounded-full text-[10px] font-bold text-white flex items-center justify-center animate-pulse">
                {unreadCount}
              </span>
            )}
          </button>

          {showNotifications && (
            <div className="absolute right-0 mt-2 w-80 glass-card shadow-2xl z-50 overflow-hidden">
              <div className="p-4 border-b border-white/[0.06] flex items-center justify-between bg-white/[0.02]">
                <h3 className="text-sm font-semibold text-white">Notifications</h3>
                <span className="text-[10px] text-on-surface-muted uppercase tracking-wider">{unreadCount} Unread</span>
              </div>
              <div className="max-h-96 overflow-y-auto">
                {notifications.length === 0 ? (
                  <div className="p-8 text-center text-sm text-on-surface-muted italic">
                    No notifications yet.
                  </div>
                ) : (
                  notifications.map((n: Notification) => (
                    <div 
                      key={n.id} 
                      className={`p-4 border-b border-white/[0.04] hover:bg-white/[0.04] transition-colors cursor-pointer ${!n.is_read ? 'bg-primary/[0.02]' : ''}`}
                      onClick={() => {
                        if (!n.is_read) markReadMutation.mutate(n.id);
                        if (n.resource_id) router.push(`/meetings/${n.resource_id}`);
                        setShowNotifications(false);
                      }}
                    >
                      <div className="flex items-start justify-between gap-2 mb-1">
                        <p className={`text-xs font-semibold ${!n.is_read ? 'text-primary-light' : 'text-white'}`}>{n.title}</p>
                        <span className="text-[10px] text-on-surface-muted whitespace-nowrap">{new Date(n.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                      </div>
                      <p className="text-[11px] text-on-surface-variant line-clamp-2 leading-relaxed">{n.message}</p>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </div>

        {/* User Avatar with Menu */}
        <div className="relative">
          <button 
            onClick={() => setShowUserMenu(!showUserMenu)}
            className="flex items-center gap-2 pl-3 pr-2 py-1.5 rounded-lg hover:bg-white/[0.04] transition-colors"
          >
            <div className="w-8 h-8 rounded-full bg-gradient-primary flex items-center justify-center text-white text-sm font-bold">
              {userName.substring(0, 2).toUpperCase()}
            </div>
            <ChevronDown className={`w-4 h-4 text-on-surface-muted transition-transform ${showUserMenu ? 'rotate-180' : ''}`} />
          </button>

          {showUserMenu && (
            <div className="absolute right-0 mt-2 w-48 glass-card py-2 shadow-2xl z-50">
              <button onClick={() => { setShowUserMenu(false); router.push('/settings'); }} className="w-full px-4 py-2 text-left text-sm text-on-surface-variant hover:bg-white/[0.04] hover:text-white flex items-center gap-2">
                <UserIcon className="w-4 h-4" /> Profile
              </button>
              <button onClick={() => { setShowUserMenu(false); router.push('/settings'); }} className="w-full px-4 py-2 text-left text-sm text-on-surface-variant hover:bg-white/[0.04] hover:text-white flex items-center gap-2">
                <Settings className="w-4 h-4" /> Settings
              </button>
              <div className="h-px bg-white/[0.06] my-1" />
              <button 
                onClick={handleSignOut}
                className="w-full px-4 py-2 text-left text-sm text-danger hover:bg-danger/10 flex items-center gap-2"
              >
                <LogOut className="w-4 h-4" /> Sign Out
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
