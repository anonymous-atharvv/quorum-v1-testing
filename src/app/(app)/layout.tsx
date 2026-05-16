"use client";

import { useEffect } from "react";
import { usePathname, useRouter } from "next/navigation";
import { useUser } from "@auth0/nextjs-auth0/client";
import Sidebar from "@/components/layout/Sidebar";
import TopBar from "@/components/layout/TopBar";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const { user: auth0User, isLoading } = useUser();
  const devToken = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;

  useEffect(() => {
    if (isLoading) return;

    if (devToken && !auth0User) {
      return;
    }

    if (!auth0User) {
      router.replace(`/login?next=${encodeURIComponent(pathname || "/dashboard")}`);
      return;
    }

    const initAuth = async () => {
      try {
        const res = await fetch("/auth/access-token");
        if (res.ok) {
          const data = await res.json();
          if (data.token) {
            localStorage.setItem("auth_token", data.token);
          }
        }
      } catch {
        router.replace(`/login?next=${encodeURIComponent(pathname || "/dashboard")}`);
      }
    };
    initAuth();
  }, [auth0User, isLoading, pathname, router, devToken]);

  const isAuthenticated = !!auth0User || !!devToken;

  if (isLoading) {
    return <div className="min-h-screen bg-surface-dim" />;
  }

  if (!isAuthenticated) {
    return <div className="min-h-screen bg-surface-dim" />;
  }

  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <div className="flex-1 ml-[240px]">
        <TopBar />
        <main className="p-8">{children}</main>
      </div>
    </div>
  );
}
