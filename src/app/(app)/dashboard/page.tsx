"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { useQuery } from "@tanstack/react-query";
import {
  Target, Users, TrendingUp, Plus,
  Calendar, FileText, ChevronRight
} from "lucide-react";
import { DecisionResponse, queries } from "@/lib/api";

const fadeUp = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.4 } },
};

export default function DashboardPage() {
  const router = useRouter();

  const { data: org } = useQuery({
    queryKey: ["org"],
    queryFn: queries.getOrg,
  });

  const { data: profile } = useQuery({
    queryKey: ["intelligence"],
    queryFn: queries.getIntelligenceProfile,
  });

  const { data: notisData } = useQuery({
    queryKey: ["notifications"],
    queryFn: () => queries.getNotifications({ unread_only: false }),
  });

  const { data: meetingsData, isLoading: isLoadingMeetings } = useQuery({
    queryKey: ["meetings", { status: "upcoming", limit: 5 }],
    queryFn: () => queries.getMeetings({ status: "upcoming", limit: 5 }),
  });

  const { data: decisionsData, isLoading: isLoadingDecisions } = useQuery({
    queryKey: ["decisions", { limit: 5 }],
    queryFn: () => queries.getDecisions({ limit: 5 }),
  });

  const unreadCount = notisData?.unread_count || 0;

  const stats = [
    { 
      label: "Active Meetings", 
      value: meetingsData?.pagination?.total?.toString() || "0", 
      change: "Upcoming", 
      changeType: "up", 
      icon: Calendar, 
      color: "text-primary-light" 
    },
    { 
      label: "Decisions Tracked", 
      value: profile?.total_decisions_tracked?.toString() || "0", 
      change: `${profile?.decisions_with_outcomes || 0} with outcomes`, 
      changeType: "up", 
      icon: Target, 
      color: "text-secondary" 
    },
    { 
      label: "Team Health", 
      value: profile?.meeting_health?.avg_survey_response_rate ? `${Math.round(profile.meeting_health.avg_survey_response_rate * 100)}%` : "0%", 
      change: "Avg Response", 
      changeType: "up", 
      icon: Users, 
      color: "text-success" 
    },
    { 
      label: "Decision Accuracy", 
      value: profile?.overall_accuracy_score ? `${profile.overall_accuracy_score}%` : "N/A", 
      change: "Historical", 
      changeType: "up", 
      icon: TrendingUp, 
      color: "text-accent-light" 
    },
  ];

  const meetings = meetingsData?.data || [];
  const recentDecisions = decisionsData?.data || [];

  return (
    <motion.div initial="hidden" animate="visible" variants={{ visible: { transition: { staggerChildren: 0.08 } } }} className="space-y-8">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-headline-lg text-white mb-1">Organization Dashboard</h1>
          <p className="text-on-surface-muted">Collective Intelligence overview for {org?.name || "your organization"}.</p>
        </div>
        <Link href="/meetings/new" className="btn-primary flex items-center gap-2">
          <Plus className="w-4 h-4" /> Structure New Meeting
        </Link>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((stat, i) => (
          <motion.div key={i} variants={fadeUp} className="glass-card p-6 flex flex-col">
            <div className="flex items-center justify-between mb-4">
              <div className={`p-2 rounded-lg bg-white/[0.04] ${stat.color}`}>
                <stat.icon className="w-5 h-5" />
              </div>
              <div className={`flex items-center gap-1 text-xs font-medium ${stat.changeType === 'up' ? 'text-success' : 'text-danger'}`}>
                {stat.change}
              </div>
            </div>
            <div className="text-3xl font-bold text-white mb-1">{stat.value}</div>
            <div className="text-xs text-on-surface-muted">{stat.label}</div>
          </motion.div>
        ))}
      </div>

      {/* Main Grid */}
      <div className="grid grid-cols-5 gap-8">
        {/* Upcoming Meetings — 3 cols */}
        <motion.div variants={fadeUp} className="col-span-3 space-y-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="section-heading mb-0">Upcoming Priority Meetings</h2>
            <Link href="/meetings" className="text-sm text-secondary hover:text-secondary-light transition-colors flex items-center gap-1">
              View All <ChevronRight className="w-4 h-4" />
            </Link>
          </div>
          <div className="glass-card overflow-hidden">
            <table className="w-full text-left">
              <thead>
                <tr className="border-b border-white/[0.06] bg-white/[0.02]">
                  <th className="px-6 py-3 text-[10px] font-bold text-on-surface-muted uppercase tracking-widest">Meeting</th>
                  <th className="px-6 py-3 text-[10px] font-bold text-on-surface-muted uppercase tracking-widest">Schedule</th>
                  <th className="px-6 py-3 text-[10px] font-bold text-on-surface-muted uppercase tracking-widest text-center">Responses</th>
                  <th className="px-6 py-3 text-[10px] font-bold text-on-surface-muted uppercase tracking-widest">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.04]">
                {isLoadingMeetings ? (
                  <tr><td colSpan={4} className="px-6 py-8 text-center text-sm text-on-surface-muted">Loading meetings...</td></tr>
                ) : meetings.length === 0 ? (
                  <tr><td colSpan={4} className="px-6 py-8 text-center text-sm text-on-surface-muted">No upcoming meetings</td></tr>
                ) : (
                  meetings.map((m) => (
                    <tr key={m.id} className="hover:bg-white/[0.02] transition-colors cursor-pointer group" onClick={() => router.push(`/meetings/${m.id}`)}>
                      <td className="px-6 py-4">
                        <p className="text-sm font-medium text-white group-hover:text-primary-light transition-colors">{m.title}</p>
                        <p className="text-[10px] text-on-surface-muted mt-0.5 capitalize">{m.platform}</p>
                      </td>
                      <td className="px-6 py-4">
                        <p className="text-sm text-on-surface-variant">{new Date(m.scheduled_at).toLocaleDateString([], { month: 'short', day: 'numeric' })}</p>
                        <p className="text-[10px] text-on-surface-muted mt-0.5">{new Date(m.scheduled_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</p>
                      </td>
                      <td className="px-6 py-4">
                        <div className="flex flex-col items-center">
                          <span className="text-xs text-white font-mono">{m.survey_response_count}/{m.survey_participant_count}</span>
                          <div className="w-16 h-1.5 bg-white/[0.06] rounded-full mt-1.5 overflow-hidden">
                            <div className="h-full bg-success" style={{ width: `${(m.survey_response_count / Math.max(m.survey_participant_count, 1)) * 100}%` }} />
                          </div>
                        </div>
                      </td>
                      <td className="px-6 py-4"><span className="badge-green">{m.status.replace("_", " ")}</span></td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </motion.div>

        {/* Recent Decisions — 2 cols */}
        <motion.div variants={fadeUp} className="col-span-2 space-y-6">
          {/* Notifications Card */}
          <div>
            <div className="flex items-center justify-between mb-4">
              <h2 className="section-heading mb-0">Notifications</h2>
              <span className="text-xs text-on-surface-muted uppercase tracking-wider">{unreadCount} Unread</span>
            </div>
            <div className="glass-card overflow-hidden divide-y divide-white/[0.04]">
              {notisData?.data && notisData.data.length > 0 ? (
                notisData.data.slice(0, 3).map((n) => (
                  <div key={n.id} className="p-4 hover:bg-white/[0.02] transition-colors cursor-pointer group" onClick={() => n.resource_id && router.push(`/meetings/${n.resource_id}`)}>
                    <div className="flex items-center gap-3 mb-1">
                      <div className={`w-1.5 h-1.5 rounded-full ${!n.is_read ? 'bg-primary-light animate-pulse' : 'bg-transparent'}`} />
                      <p className="text-xs font-semibold text-white group-hover:text-primary-light transition-colors">{n.title}</p>
                    </div>
                    <p className="text-[11px] text-on-surface-variant line-clamp-1 ml-4.5">{n.message}</p>
                  </div>
                ))
              ) : (
                <div className="p-10 text-center text-sm text-on-surface-muted italic">
                  No notifications
                </div>
              )}
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-4">
              <h2 className="section-heading mb-0">Recent Decisions</h2>
              <Link href="/decisions" className="text-sm text-secondary hover:text-secondary-light transition-colors flex items-center gap-1">
                View All <ChevronRight className="w-4 h-4" />
              </Link>
            </div>
            <div className="space-y-3">
              {isLoadingDecisions ? (
                <div className="p-5 text-center text-sm text-on-surface-muted">Loading...</div>
              ) : recentDecisions.length === 0 ? (
                <div className="p-5 text-center text-sm text-on-surface-muted">No recent decisions</div>
              ) : (
                recentDecisions.map((d: DecisionResponse) => (
                  <Link href={`/decisions/${d.id}`} key={d.id} className="glass-card-hover p-5 block">
                    <div className="flex items-start justify-between mb-2">
                      <h3 className="text-sm font-medium text-white leading-snug">{d.title}</h3>
                      <span className="text-xs text-on-surface-muted whitespace-nowrap ml-3">{new Date(d.created_at).toLocaleDateString()}</span>
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="badge-cyan">{d.post_mortem_status}</span>
                      <div className="flex items-center gap-1">
                        <span className="text-xs text-on-surface-muted">Confidence:</span>
                        <div className="flex gap-0.5">
                          {[...Array(10)].map((_, j) => (
                            <div
                              key={j}
                              className={`w-1.5 h-3 rounded-sm ${j < (d.team_confidence || 0) * 10 ? "bg-primary" : "bg-white/[0.06]"}`}
                            />
                          ))}
                        </div>
                      </div>
                    </div>
                  </Link>
                ))
              )}
            </div>
          </div>
        </motion.div>
      </div>

      {/* Quick Actions */}
      <motion.div variants={fadeUp} className="flex items-center gap-4 bg-white/[0.02] border border-white/[0.06] rounded-2xl p-6">
        <div className="flex-1">
          <h3 className="text-lg font-semibold text-white mb-1">Ready to improve decision quality?</h3>
          <p className="text-sm text-on-surface-muted">The AI engine is calibrated and ready to design your next survey.</p>
        </div>
        <div className="flex items-center gap-3">
          <Link href="/intelligence" className="btn-ghost text-sm py-2 px-4 flex items-center gap-1.5">
            <TrendingUp className="w-3.5 h-3.5" /> View Insights
          </Link>
          <button className="btn-ghost text-sm py-2 px-4 flex items-center gap-1.5">
            <FileText className="w-3.5 h-3.5" /> Generate Report
          </button>
        </div>
      </motion.div>
    </motion.div>
  );
}
