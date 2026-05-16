"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { useQuery } from "@tanstack/react-query";
import {
  Calendar, Plus, Clock, Users
} from "lucide-react";
import { Meeting, queries } from "@/lib/api";

const fadeUp = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.4 } },
};

export default function MeetingsPage() {
  const { data: upcomingData, isLoading: isLoadingUpcoming } = useQuery({
    queryKey: ["meetings", { status: "upcoming" }],
    queryFn: () => queries.getMeetings({ status: "upcoming" }),
  });

  const { data: pastData, isLoading: isLoadingPast } = useQuery({
    queryKey: ["meetings", { status: "past" }],
    queryFn: () => queries.getMeetings({ status: "past" }),
  });

  const upcomingMeetings = upcomingData?.data || [];
  const pastMeetings = pastData?.data || [];

  return (
    <motion.div initial="hidden" animate="visible" variants={{ visible: { transition: { staggerChildren: 0.08 } } }}>
      {/* Header */}
      <motion.div variants={fadeUp} className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-headline-lg text-white flex items-center gap-3">
            <Calendar className="w-7 h-7 text-secondary" /> Meetings
          </h1>
          <p className="text-body-sm text-on-surface-muted mt-1">Manage upcoming and past meetings</p>
        </div>
        <Link href="/meetings/new" className="btn-primary flex items-center gap-2">
          <Plus className="w-4 h-4" /> New Meeting
        </Link>
      </motion.div>

      {/* Upcoming */}
      <motion.div variants={fadeUp} className="mb-10">
        <h2 className="text-lg font-semibold text-white mb-4">Upcoming</h2>
        {isLoadingUpcoming ? (
          <div className="text-on-surface-muted p-5 text-center">Loading upcoming meetings...</div>
        ) : upcomingMeetings.length === 0 ? (
          <div className="glass-card p-10 text-center">
            <div className="w-16 h-16 rounded-full bg-white/[0.04] flex items-center justify-center mx-auto mb-4">
              <Calendar className="w-8 h-8 text-on-surface-muted" />
            </div>
            <h3 className="text-lg font-medium text-white mb-1">No upcoming meetings</h3>
            <p className="text-sm text-on-surface-muted mb-6">Schedule your first meeting to get started.</p>
            <Link href="/meetings/new" className="btn-primary inline-flex items-center gap-2">
              <Plus className="w-4 h-4" /> Schedule Meeting
            </Link>
          </div>
        ) : (
          <div className="grid grid-cols-2 gap-5">
            {upcomingMeetings.map((m: Meeting) => (
              <Link href={`/meetings/${m.id}`} key={m.id} className="glass-card-hover p-6 block">
                <div className="flex items-start justify-between mb-3">
                  <div>
                    <h3 className="text-base font-semibold text-white">{m.title}</h3>
                    <p className="text-xs text-on-surface-muted mt-0.5 flex items-center gap-1.5">
                      <Clock className="w-3 h-3" /> {new Date(m.scheduled_at).toLocaleString()} • {m.duration_minutes} min
                    </p>
                  </div>
                  <span className={m.status === "draft" ? "badge-amber" : "badge-cyan"}>{m.status.replace("_", " ")}</span>
                </div>

                <div className="flex items-center gap-4 text-xs text-on-surface-muted mb-4">
                  <span className="flex items-center gap-1"><Users className="w-3 h-3" /> {m.survey_participant_count || 0} participants</span>
                </div>

                {m.survey_response_count > 0 && (
                  <div className="mb-3">
                    <div className="flex items-center justify-between text-xs mb-1">
                      <span className="text-on-surface-muted">Survey responses</span>
                      <span className="text-secondary font-medium">{m.survey_response_count}/{m.survey_participant_count}</span>
                    </div>
                    <div className="w-full h-2 bg-white/[0.06] rounded-full overflow-hidden">
                      <div
                        className="h-full bg-gradient-to-r from-primary to-secondary rounded-full transition-all"
                        style={{ width: `${(m.survey_response_count / Math.max(m.survey_participant_count, 1)) * 100}%` }}
                      />
                    </div>
                  </div>
                )}
              </Link>
            ))}
          </div>
        )}
      </motion.div>

      {/* Past Meetings */}
      <motion.div variants={fadeUp}>
        <h2 className="text-lg font-semibold text-white mb-4">Past Meetings</h2>
        <div className="glass-card overflow-hidden">
          <table className="w-full">
            <thead>
              <tr className="border-b border-white/[0.06]">
                <th className="text-left text-label-sm text-on-surface-muted uppercase tracking-widest px-5 py-3">Meeting</th>
                <th className="text-left text-label-sm text-on-surface-muted uppercase tracking-widest px-5 py-3">Date</th>
                <th className="text-left text-label-sm text-on-surface-muted uppercase tracking-widest px-5 py-3">Status</th>
              </tr>
            </thead>
            <tbody>
              {isLoadingPast ? (
                <tr><td colSpan={3} className="px-5 py-4 text-center text-sm text-on-surface-muted">Loading past meetings...</td></tr>
              ) : pastMeetings.length === 0 ? (
                <tr><td colSpan={3} className="px-5 py-4 text-center text-sm text-on-surface-muted">No past meetings</td></tr>
              ) : (
                pastMeetings.map((m: Meeting) => (
                  <tr key={m.id} className="table-row cursor-pointer">
                    <td className="px-5 py-4">
                      <Link href={`/meetings/${m.id}/report`} className="font-medium text-white hover:text-primary-light transition-colors">
                        {m.title}
                      </Link>
                    </td>
                    <td className="px-5 py-4 text-sm text-on-surface-variant">{new Date(m.scheduled_at).toLocaleDateString()}</td>
                    <td className="px-5 py-4"><span className="badge-green">{m.status.replace("_", " ")}</span></td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </motion.div>
    </motion.div>
  );
}
