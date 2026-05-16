"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  Share2, Clock, Users, Zap, Brain, FileText,
  PlayCircle, ChevronRight, Sparkles, Copy, Shield, AlertTriangle
} from "lucide-react";
import { Meeting, mutations, queries } from "@/lib/api";
import { toast } from "sonner";

const fadeUp = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.4 } },
};

export default function MeetingDetailPage({ params }: { params: { id: string } }) {
  const id = params.id;
  const router = useRouter();
  
  const { data: meeting, isLoading, refetch } = useQuery({
    queryKey: ["meeting", id],
    queryFn: () => queries.getMeeting(id),
  });

  const { data: alerts } = useQuery({
    queryKey: ["meeting-alerts", id],
    queryFn: () => queries.getPreMeetingAlerts(id),
    enabled: !!meeting,
  });

  const analyzeSurveysMutation = useMutation({
    mutationFn: () => mutations.analyzeSurveys(id),
    onSuccess: () => {
      toast.success("Survey analysis complete!");
      refetch();
    },
    onError: (err) => {
      console.error("Failed to analyze surveys:", err);
      toast.error("Failed to analyze surveys. Make sure there are responses.");
    }
  });

  const handleGenerateSurvey = async () => {
    try {
      await mutations.generateSurvey(id);
      toast.success("AI survey generated successfully.");
      refetch();
    } catch (err) {
      console.error("Failed to generate survey:", err);
      toast.error("Failed to generate survey. Please check if agenda items are set.");
    }
  };

  const handleAnalyzeSurveys = async () => {
    analyzeSurveysMutation.mutate();
  };

  const handleStartLive = async () => {
    try {
      await mutations.startMeeting(id);
      toast.success("Live session started.");
      router.push(`/meetings/${id}/live`);
    } catch (err) {
      console.error("Failed to start meeting:", err);
      toast.error("Failed to start live session, redirecting anyway for demo resilience.");
      // Even if API fails, allow entry for demo resilience
      router.push(`/meetings/${id}/live`);
    }
  };

  if (isLoading) {
    return <div className="text-center p-10 text-on-surface-muted">Loading meeting...</div>;
  }

  if (!meeting) {
    return <div className="text-center p-10 text-on-surface-muted">Meeting not found</div>;
  }

  const responseRate = meeting.survey_participant_count > 0 
    ? (meeting.survey_response_count / meeting.survey_participant_count) * 100 
    : 0;

  return (
    <motion.div initial="hidden" animate="visible" variants={{ visible: { transition: { staggerChildren: 0.08 } } }}>
      {/* Breadcrumb */}
      <motion.div variants={fadeUp} className="mb-8">
        <div className="flex items-center gap-2 text-sm text-on-surface-muted mb-3">
          <Link href="/meetings" className="hover:text-white transition-colors">Meetings</Link>
          <span>/</span>
          <span className="text-white">{meeting.title}</span>
        </div>
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-headline-lg text-white mb-1">{meeting.title}</h1>
            <p className="text-sm text-on-surface-muted flex items-center gap-3">
              <span className="flex items-center gap-1"><Clock className="w-3 h-3" /> {new Date(meeting.scheduled_at).toLocaleString()} • {meeting.duration_minutes} min</span>
              <span className="flex items-center gap-1"><Users className="w-3 h-3" /> {meeting.survey_participant_count || 0} participants</span>
              <span className={meeting.status === "draft" ? "badge-amber" : "badge-cyan"}>{meeting.status.replace("_", " ")}</span>
            </p>
          </div>
          <div className="flex gap-3">
            {meeting.status === "draft" && (
              <button 
                onClick={handleGenerateSurvey}
                className="btn-secondary text-sm flex items-center gap-2"
              >
                <Sparkles className="w-4 h-4" /> Generate AI Survey
              </button>
            )}
            <button className="btn-ghost text-sm flex items-center gap-2"><Share2 className="w-4 h-4" /> Share</button>
            <button 
              onClick={handleStartLive}
              className="btn-primary text-sm flex items-center gap-2"
            >
              <PlayCircle className="w-4 h-4" /> Start Live Session
            </button>
          </div>
        </div>
      </motion.div>

      <div className="grid grid-cols-3 gap-6">
        {/* Main — Left 2 cols */}
        <div className="col-span-2 space-y-6">
          {/* Meeting Phases */}
          <motion.div variants={fadeUp}>
            <h2 className="text-lg font-semibold text-white mb-4">Meeting Phases</h2>
            <div className="grid grid-cols-3 gap-4">
              {/* Phase 1: Survey */}
              <div className="glass-card p-5 border-l-4 border-secondary">
                <div className="flex items-center gap-2 mb-3">
                  <Brain className="w-5 h-5 text-secondary" />
                  <span className="text-label-sm text-secondary uppercase tracking-widest">Before</span>
                </div>
                <h3 className="text-sm font-semibold text-white mb-2">Anonymous Survey</h3>
                <div className="mb-3">
                  <div className="flex items-center justify-between text-xs mb-1">
                    <span className="text-on-surface-muted">Response rate</span>
                    <span className="text-secondary font-medium">{meeting.survey_response_count || 0}/{meeting.survey_participant_count || 0}</span>
                  </div>
                  <div className="w-full h-2 bg-white/[0.06] rounded-full overflow-hidden">
                    <div className="h-full bg-secondary rounded-full" style={{ width: `${responseRate}%` }} />
                  </div>
                </div>
                {meeting.tension_map ? (
                  <Link href={`/meetings/${id}/brief`} className="text-xs text-secondary hover:underline flex items-center gap-1">
                    View Tension Map <ChevronRight className="w-3 h-3" />
                  </Link>
                ) : (
                  <button 
                    onClick={handleAnalyzeSurveys}
                    disabled={analyzeSurveysMutation.isPending || meeting.survey_response_count < 1}
                    className="text-xs text-secondary hover:underline flex items-center gap-1 disabled:opacity-50"
                  >
                    {analyzeSurveysMutation.isPending ? "Analyzing..." : "Analyze Responses"} <ChevronRight className="w-3 h-3" />
                  </button>
                )}
              </div>

              {/* Phase 2: Live */}
              <div className="glass-card p-5 border-l-4 border-primary">
                <div className="flex items-center gap-2 mb-3">
                  <Zap className="w-5 h-5 text-primary-light" />
                  <span className="text-label-sm text-primary-light uppercase tracking-widest">During</span>
                </div>
                <h3 className="text-sm font-semibold text-white mb-2">Live Intelligence</h3>
                <p className="text-xs text-on-surface-muted mb-3">
                  HiPPO detection, groupthink alerts, and missing perspective prompts.
                </p>
                <Link href={`/meetings/${id}/live`} className="text-xs text-primary-light hover:underline flex items-center gap-1">
                  Start Session <ChevronRight className="w-3 h-3" />
                </Link>
              </div>

              {/* Phase 3: After */}
              <div className="glass-card p-5 border-l-4 border-accent">
                <div className="flex items-center gap-2 mb-3">
                  <FileText className="w-5 h-5 text-accent-light" />
                  <span className="text-label-sm text-accent-light uppercase tracking-widest">After</span>
                </div>
                <h3 className="text-sm font-semibold text-white mb-2">Post-Meeting Report</h3>
                <p className="text-xs text-on-surface-muted mb-3">
                  AI-generated post-mortem, decision capture, outcome tracking.
                </p>
                <Link href={`/meetings/${id}/report`} className="text-xs text-accent-light hover:underline flex items-center gap-1">
                  View Report <ChevronRight className="w-3 h-3" />
                </Link>
              </div>
            </div>
          </motion.div>

          {/* Agenda */}
          <motion.div variants={fadeUp}>
            <h2 className="text-lg font-semibold text-white mb-4">Meeting Agenda</h2>
            <div className="glass-card divide-y divide-white/[0.04]">
              {meeting.agenda_items?.length > 0 ? (
                meeting.agenda_items.map((item: Meeting["agenda_items"][number], i: number) => (
                  <div key={i} className="px-6 py-4 flex items-center justify-between">
                    <div className="flex items-center gap-4">
                      <span className="w-8 h-8 rounded-full bg-white/[0.04] flex items-center justify-center text-sm font-medium text-on-surface-muted">
                        {i + 1}
                      </span>
                      <div>
                        <p className="text-sm font-medium text-white">{item.title}</p>
                        <p className="text-xs text-on-surface-muted">{item.type || "discussion"}</p>
                      </div>
                    </div>
                    <span className="text-xs text-on-surface-muted">{item.duration_mins} min</span>
                  </div>
                ))
              ) : (
                <div className="px-6 py-4 text-sm text-on-surface-muted">No agenda items set.</div>
              )}
            </div>
          </motion.div>

          {/* AI Preview */}
          {meeting.tension_map && (
            <motion.div variants={fadeUp}>
              <div className="glass-card p-6 border border-primary/20">
                <div className="flex items-center gap-2 mb-3">
                  <Sparkles className="w-5 h-5 text-primary-light" />
                  <h3 className="text-sm font-semibold text-white">AI Insight Preview</h3>
                </div>
                <p className="text-sm text-on-surface-variant leading-relaxed mb-3">
                  Based on {meeting.survey_response_count} survey responses, Quorum has identified tension areas.
                </p>
                <Link href={`/meetings/${id}/brief`} className="btn-ghost text-sm py-2 px-4 inline-flex items-center gap-2">
                  <Brain className="w-4 h-4" /> View Full Facilitator Brief
                </Link>
              </div>
            </motion.div>
          )}
        </div>

        {/* Right Panel */}
        <motion.div variants={fadeUp} className="space-y-6">
          {/* Meeting Details Card */}
          <div className="glass-card p-5">
            <h3 className="text-sm font-semibold text-white mb-4">Details</h3>
            <div className="space-y-3 text-sm">
              <div className="flex justify-between"><span className="text-on-surface-muted">Facilitator</span><span className="text-white">Admin</span></div>
              <div className="flex justify-between">
                <span className="text-on-surface-muted">Platform</span>
                <span className="text-white capitalize">{meeting.platform || "N/A"}</span>
              </div>
              <div className="flex justify-between"><span className="text-on-surface-muted">Duration</span><span className="text-white">{meeting.duration_minutes} min</span></div>
            </div>
            
            {meeting.platform_join_url && (
              <div className="mt-4 pt-4 border-t border-white/[0.06]">
                <p className="text-[10px] text-on-surface-muted uppercase tracking-widest mb-2 font-bold">Join Link</p>
                <div className="flex items-center gap-2">
                  <a 
                    href={meeting.platform_join_url} 
                    target="_blank" 
                    rel="noreferrer"
                    className="flex-1 bg-black/20 rounded px-3 py-2 text-xs text-primary-light truncate hover:underline"
                  >
                    {meeting.platform_join_url}
                  </a>
                  <button 
                    onClick={() => {
                      navigator.clipboard.writeText(meeting.platform_join_url!);
                      toast.success("Join link copied!");
                    }}
                    className="p-2 rounded bg-white/[0.04] hover:bg-white/[0.08]"
                  >
                    <Copy className="w-3 h-3 text-on-surface-muted" />
                  </button>
                </div>
              </div>
            )}
          </div>

          {/* Pre-Meeting Pattern Alerts */}
          {alerts && alerts.length > 0 && (
            <div className="glass-card p-5 border-l-4 border-accent">
              <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-accent-light" /> Pattern Alerts
              </h3>
              <div className="space-y-4">
                {alerts.map((alert, i) => (
                  <div key={i} className="space-y-2">
                    <p className="text-xs font-bold text-accent-light uppercase">{alert.title}</p>
                    <p className="text-xs text-on-surface-muted leading-relaxed">{alert.message}</p>
                    <div className="bg-white/[0.04] rounded p-2 border border-white/[0.08]">
                      <p className="text-[10px] text-accent-light font-semibold mb-1 uppercase tracking-wider">Suggested Intervention</p>
                      <p className="text-xs text-white italic">&ldquo;{alert.intervention}&rdquo;</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Survey Link */}
          <div className="glass-card p-5">
            <h3 className="text-sm font-semibold text-white mb-3">Survey Link</h3>
            <div className="flex gap-2">
              <div className="flex-1 bg-black/20 rounded-lg px-3 py-2 text-xs text-on-surface-muted font-mono truncate">
                https://app.quorum.ai/survey/{id}
              </div>
              <button 
                onClick={() => {
                  navigator.clipboard.writeText(`https://app.quorum.ai/survey/${id}`);
                  toast.success("Survey link copied to clipboard!");
                }}
                className="p-2 rounded-lg bg-white/[0.04] hover:bg-white/[0.08] transition-colors"
              >
                <Copy className="w-4 h-4 text-on-surface-muted" />
              </button>
            </div>
            <div className="flex items-center gap-2 mt-2 text-xs text-on-surface-muted">
              <Shield className="w-3 h-3 text-success" />
              <span>No login required • Fully anonymous</span>
            </div>
          </div>
        </motion.div>
      </div>
    </motion.div>
  );
}
