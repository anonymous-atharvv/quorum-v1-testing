"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { useQuery } from "@tanstack/react-query";
import {
  Share2, Download, Brain, Zap, AlertTriangle,
  Users, CheckCircle2, Clock, Sparkles, Shield, MessageSquare, Eye
} from "lucide-react";
import { queries } from "@/lib/api";
import { toast } from "sonner";

const fadeUp = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.4 } },
};

type TensionArea = {
  topic: string;
  tension_score: number;
  summary: string;
  perspective_a: string;
  perspective_b: string;
  recommended_question: string;
};

type ConsensusArea = {
  topic: string;
  summary: string;
  agreement_score: number;
};

export default function FacilitatorBriefPage({ params }: { params: { id: string } }) {
  const id = params.id;
  
  const { data: meeting, isLoading, refetch } = useQuery({
    queryKey: ["meeting", id],
    queryFn: () => queries.getMeeting(id),
  });

  const handleGenerateBrief = async () => {
    try {
      await queries.generateTensionMap(id);
      toast.success("Facilitator brief generated successfully!");
      refetch();
    } catch (err) {
      console.error("Failed to generate brief:", err);
      toast.error("Failed to generate brief. Make sure there are survey responses.");
    }
  };

  if (isLoading) {
    return <div className="text-center p-10 text-on-surface-muted">Loading brief...</div>;
  }

  if (!meeting) {
    return <div className="text-center p-10 text-on-surface-muted">Meeting not found</div>;
  }

  const tensionMap = meeting.tension_map;
  const tensionAreas = (tensionMap?.tension_areas || []) as TensionArea[];
  const consensusAreas = (tensionMap?.consensus_areas || []) as ConsensusArea[];
  const watchList = tensionMap?.watch_list || [];
  const missingFromConversation = tensionMap?.missing_from_conversation || [];
  const hasTensions = tensionAreas.length > 0;

  return (
    <motion.div initial="hidden" animate="visible" variants={{ visible: { transition: { staggerChildren: 0.08 } } }}>
      {/* Header */}
      <motion.div variants={fadeUp} className="mb-8">
        <div className="flex items-center gap-2 text-sm text-on-surface-muted mb-3">
          <Link href="/meetings" className="hover:text-white transition-colors">Meetings</Link>
          <span>/</span>
          <Link href={`/meetings/${id}`} className="hover:text-white transition-colors">{meeting.title}</Link>
          <span>/</span>
          <span className="text-white">Facilitator Brief</span>
        </div>
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-headline-lg text-white mb-1">{meeting.title}</h1>
            <p className="text-sm text-on-surface-muted flex items-center gap-3">
              <span>{new Date(meeting.scheduled_at).toLocaleString()} • {meeting.duration_minutes} min</span>
              <span className="flex items-center gap-1"><Users className="w-3 h-3" /> {meeting.survey_participant_count} participants</span>
              {hasTensions ? (
                <span className="badge-green flex items-center gap-1"><CheckCircle2 className="w-3 h-3" /> Brief Ready</span>
              ) : (
                <span className="badge-amber flex items-center gap-1"><Clock className="w-3 h-3" /> Pending Analysis</span>
              )}
            </p>
          </div>
          <div className="flex gap-3">
            <button className="btn-ghost text-sm flex items-center gap-2"><Share2 className="w-4 h-4" /> Share</button>
            <button onClick={() => window.print()} className="btn-ghost text-sm flex items-center gap-2"><Download className="w-4 h-4" /> PDF</button>
          </div>
        </div>
      </motion.div>

      {!hasTensions ? (
        <motion.div variants={fadeUp} className="glass-card p-12 text-center">
          <div className="w-20 h-20 rounded-full bg-primary/10 flex items-center justify-center mx-auto mb-6">
            <Brain className="w-10 h-10 text-primary-light" />
          </div>
          <h2 className="text-2xl font-bold text-white mb-2">Generate Facilitator Brief</h2>
          <p className="text-on-surface-muted max-w-md mx-auto mb-8">
            Quorum has received {meeting.survey_response_count} responses. 
            Run the AI tension analysis to uncover hidden disagreements and get facilitator recommendations.
          </p>
          <button 
            onClick={handleGenerateBrief}
            className="btn-primary px-8 py-3 flex items-center gap-2 mx-auto"
            disabled={meeting.survey_response_count === 0}
          >
            <Sparkles className="w-5 h-5" /> Analyze Surveys & Generate Brief
          </button>
          {meeting.survey_response_count === 0 && (
             <p className="text-xs text-danger-light mt-4">Waiting for at least one response to begin analysis.</p>
          )}
        </motion.div>
      ) : (
        <div className="grid grid-cols-3 gap-6">
          {/* Tension Map — Main */}
          <motion.div variants={fadeUp} className="col-span-2 space-y-5">
            <h2 className="text-lg font-semibold text-white flex items-center gap-2">
              <Zap className="w-5 h-5 text-accent" /> Tension Map
            </h2>

            {tensionAreas.map((t, i: number) => (
              <div key={i} className="glass-card p-6 border-l-4" style={{
                borderLeftColor: t.tension_score > 0.7 ? "#FF5252" : t.tension_score > 0.4 ? "#FFAB00" : "#00C853"
              }}>
                <div className="flex items-center justify-between mb-3">
                  <h3 className="text-base font-semibold text-white">{t.topic}</h3>
                  <div className="flex items-center gap-3">
                    <span className={t.tension_score > 0.7 ? "badge-red" : t.tension_score > 0.4 ? "badge-amber" : "badge-green"}>
                      {t.tension_score > 0.7 ? "HIGH" : t.tension_score > 0.4 ? "MEDIUM" : "LOW"}
                    </span>
                    <div className="flex items-center gap-2">
                      <span className="text-xs text-on-surface-muted">Tension:</span>
                      <div className="w-20 h-2 bg-white/[0.06] rounded-full overflow-hidden">
                        <div
                          className="h-full rounded-full"
                          style={{
                            width: `${t.tension_score * 100}%`,
                            background: t.tension_score > 0.7 ? "#FF5252" : t.tension_score > 0.4 ? "#FFAB00" : "#00C853"
                          }}
                        />
                      </div>
                      <span className="text-xs font-mono text-white">{t.tension_score.toFixed(2)}</span>
                    </div>
                  </div>
                </div>

                <p className="text-sm text-on-surface-variant mb-4">{t.summary}</p>

                {/* Perspective Split */}
                <div className="grid grid-cols-2 gap-4">
                  <div className="bg-white/[0.02] rounded-lg p-4 border border-white/[0.04]">
                    <p className="text-label-sm text-on-surface-muted mb-1">Perspective A</p>
                    <p className="text-sm text-white italic">&ldquo;{t.perspective_a}&rdquo;</p>
                  </div>
                  <div className="bg-white/[0.02] rounded-lg p-4 border border-white/[0.04]">
                    <p className="text-label-sm text-on-surface-muted mb-1">Perspective B</p>
                    <p className="text-sm text-white italic">&ldquo;{t.perspective_b}&rdquo;</p>
                  </div>
                </div>
                
                <div className="mt-4 p-3 bg-accent/5 rounded border border-accent/20">
                  <p className="text-xs font-semibold text-accent-light flex items-center gap-1.5 mb-1">
                    <MessageSquare className="w-3.5 h-3.5" /> Recommended Opening Question:
                  </p>
                  <p className="text-sm text-white italic">&ldquo;{t.recommended_question}&rdquo;</p>
                </div>
              </div>
            ))}

            {/* Consensus Areas */}
            {consensusAreas.length > 0 && (
              <>
                <h2 className="text-lg font-semibold text-white flex items-center gap-2 mt-8">
                  <CheckCircle2 className="w-5 h-5 text-success" /> Consensus Areas
                </h2>
                <div className="grid grid-cols-2 gap-4">
                  {consensusAreas.map((c, i: number) => (
                    <div key={i} className="glass-card p-4 border border-success/20">
                      <h4 className="text-sm font-semibold text-white mb-1">{c.topic}</h4>
                      <p className="text-xs text-on-surface-variant mb-2">{c.summary}</p>
                      <div className="flex items-center gap-2">
                        <span className="text-[10px] text-on-surface-muted uppercase tracking-tighter">Agreement</span>
                        <div className="flex-1 h-1 bg-white/[0.04] rounded-full overflow-hidden">
                          <div className="h-full bg-success" style={{ width: `${c.agreement_score * 100}%` }} />
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </>
            )}
          </motion.div>

          {/* Right Panel */}
          <motion.div variants={fadeUp} className="space-y-6">
            {/* Survey Stats */}
            <div className="glass-card p-5">
              <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
                <Brain className="w-4 h-4 text-primary-light" /> Survey Stats
              </h3>
              <div className="flex justify-center mb-4">
                <div className="relative w-24 h-24">
                  <svg viewBox="0 0 100 100" className="w-full h-full -rotate-90">
                    <circle cx="50" cy="50" r="42" fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="8" />
                    <circle cx="50" cy="50" r="42" fill="none" stroke="url(#progressGrad)" strokeWidth="8" strokeLinecap="round" 
                      strokeDasharray={`${(meeting.survey_response_rate || 0) * 100 * 2.64} ${100 * 2.64}`} />
                    <defs>
                      <linearGradient id="progressGrad"><stop offset="0%" stopColor="#6C5CE7" /><stop offset="100%" stopColor="#00D2FF" /></linearGradient>
                    </defs>
                  </svg>
                  <div className="absolute inset-0 flex flex-col items-center justify-center">
                    <span className="text-xl font-bold text-white">{meeting.survey_response_count}/{meeting.survey_participant_count}</span>
                    <span className="text-[10px] text-on-surface-muted">{Math.round((meeting.survey_response_rate || 0) * 100)}%</span>
                  </div>
                </div>
              </div>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-on-surface-muted">Analyzed at</span>
                  <span className="text-white text-xs">
                    {meeting.tension_map_generated_at
                      ? new Date(meeting.tension_map_generated_at).toLocaleTimeString()
                      : "N/A"}
                  </span>
                </div>
              </div>
              <div className="mt-3 pt-3 border-t border-white/[0.04] flex items-center gap-2 text-xs text-on-surface-muted">
                <Shield className="w-3 h-3 text-success" />
                <span>Anonymity preserved</span>
              </div>
            </div>

            {/* Recommendations */}
            <div>
              <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-accent" /> AI Recommendations
              </h3>
              <div className="space-y-3">
                 <div className="glass-card p-4">
                    <div className="flex items-center gap-2 mb-2">
                      <MessageSquare className="w-4 h-4 text-primary-light" />
                      <span className="text-label-sm text-on-surface-muted">Opening Strategy</span>
                    </div>
                    <p className="text-sm text-on-surface-variant leading-relaxed italic">&ldquo;{meeting.facilitator_brief}&rdquo;</p>
                 </div>
                 
                 <div className="glass-card p-4">
                    <div className="flex items-center gap-2 mb-2">
                      <Eye className="w-4 h-4 text-secondary" />
                      <span className="text-label-sm text-on-surface-muted">Watch For</span>
                    </div>
                    <ul className="space-y-1.5">
                      {watchList.map((item: string, i: number) => (
                        <li key={i} className="text-xs text-on-surface-variant flex items-start gap-2">
                          <span className="w-1 h-1 rounded-full bg-secondary mt-1.5 shrink-0" />
                          {item}
                        </li>
                      ))}
                    </ul>
                 </div>

                 {missingFromConversation.length > 0 && (
                   <div className="glass-card p-4 border border-warning/20">
                      <div className="flex items-center gap-2 mb-2">
                        <AlertTriangle className="w-4 h-4 text-warning" />
                        <span className="text-label-sm text-on-surface-muted">Missing Perspective</span>
                      </div>
                      <p className="text-xs text-on-surface-variant">
                        {missingFromConversation[0]}
                      </p>
                   </div>
                 )}
              </div>
            </div>
          </motion.div>
        </div>
      )}
    </motion.div>
  );
}
