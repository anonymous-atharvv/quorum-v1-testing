"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import {
  CheckCircle2, XCircle, Clock, AlertTriangle, Brain, Target,
  ChevronRight, FileText, Sparkles, BarChart3, Download
} from "lucide-react";
import { mutations, queries } from "@/lib/api";
import { toast } from "sonner";

const fadeUp = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.4 } },
};

type DecisionOption = {
  name?: string;
  title?: string;
  chosen?: boolean;
  pros?: string[];
  cons?: string[];
};

type DecisionAssumption = {
  failed?: boolean;
  text?: string;
  description?: string;
  confidence?: number;
};

type DecisionDissent = string | { text?: string };

type OutcomePayload = {
  check_in_period: "30d" | "90d" | "180d" | "adhoc";
  outcome_verdict: "correct" | "partially_correct" | "incorrect";
  outcome_description: string;
  what_we_got_right: string;
  what_we_missed: string;
  key_assumptions_that_failed: string[];
  lessons_learned: string;
};

export default function DecisionDetailPage({ params }: { params: { id: string } }) {
  const id = params.id;
  
  const { data: decision, isLoading, refetch } = useQuery({
    queryKey: ["decision", id],
    queryFn: () => queries.getDecision(id),
  });

  const { data: relatedDecisions } = useQuery({
    queryKey: ["related-decisions", id],
    queryFn: () => queries.findSimilarDecisions(id),
    enabled: !!decision,
  });

  const [isRecordingOutcome, setIsRecordingOutcome] = useState(false);
  const [outcomeVerdict, setOutcomeVerdict] = useState<
    "correct" | "partially_correct" | "incorrect"
  >("correct");
  const [outcomeDesc, setOutcomeDesc] = useState("");
  const [whatRight, setWhatRight] = useState("");
  const [whatMissed, setWhatMissed] = useState("");
  const [lessons, setLessons] = useState("");
  const [failedAssumptions, setFailedAssumptions] = useState<string[]>([]);
  const [checkInPeriod, setCheckInPeriod] = useState<
    "30d" | "90d" | "180d" | "adhoc"
  >("30d");

  const recordOutcomeMutation = useMutation({
    mutationFn: (data: OutcomePayload) => mutations.recordOutcome(id, data),
    onSuccess: () => {
      setIsRecordingOutcome(false);
      toast.success("Outcome check-in recorded successfully!");
      refetch();
    },
    onError: () => {
      toast.error("Failed to record outcome.");
    }
  });

  const handleRecordOutcome = (e: React.FormEvent) => {
    e.preventDefault();
    recordOutcomeMutation.mutate({
      check_in_period: checkInPeriod,
      outcome_verdict: outcomeVerdict,
      outcome_description: outcomeDesc,
      what_we_got_right: whatRight,
      what_we_missed: whatMissed,
      key_assumptions_that_failed: failedAssumptions,
      lessons_learned: lessons,
    });
  };

  const toggleAssumption = (text: string) => {
    setFailedAssumptions(prev => 
      prev.includes(text) ? prev.filter(t => t !== text) : [...prev, text]
    );
  };

  const handleExportAudit = async () => {
    try {
      const logs = await queries.exportDecisionAudit(id);
      const blob = new Blob([JSON.stringify(logs, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `decision-${id}-audit.json`;
      a.click();
      toast.success("Audit log exported successfully!");
    } catch (err) {
      console.error("Export failed:", err);
      toast.error("Failed to export audit log.");
    }
  };

  if (isLoading) {
    return <div className="text-center p-10 text-on-surface-muted">Loading decision...</div>;
  }

  if (!decision) {
    return <div className="text-center p-10 text-on-surface-muted">Decision not found</div>;
  }

  return (
    <motion.div initial="hidden" animate="visible" variants={{ visible: { transition: { staggerChildren: 0.08 } } }} className="space-y-8">
      {/* Breadcrumb & Title */}
      <motion.div variants={fadeUp} className="mb-4">
        <div className="flex items-center gap-2 text-sm text-on-surface-muted mb-3">
          <Link href="/decisions" className="hover:text-white transition-colors">Decisions</Link>
          <span>/</span>
          <span className="text-white truncate max-w-md">{decision.title}</span>
        </div>
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-headline-lg text-white mb-2">{decision.title}</h1>
            <div className="flex items-center gap-4 text-sm text-on-surface-muted">
              <span>{new Date(decision.created_at).toLocaleDateString()}</span>
              <span className="badge-violet">{decision.domain}</span>
              <span className="bg-white/[0.04] px-2 py-0.5 rounded text-xs">{decision.decision_type}</span>
            </div>
          </div>
          <button 
            onClick={handleExportAudit}
            className="btn-ghost text-sm flex items-center gap-2"
          >
            <Download className="w-4 h-4" /> Export Audit Log
          </button>
        </div>
      </motion.div>

      {/* Outcome Recording Modal */}
      {isRecordingOutcome && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-[100] flex items-center justify-center p-4">
          <motion.div initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} className="glass-card max-w-2xl w-full p-6 max-h-[90vh] overflow-y-auto">
            <h2 className="text-xl font-bold text-white mb-4">Record Outcome Check-in</h2>
            <form onSubmit={handleRecordOutcome} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-xs text-on-surface-muted uppercase mb-1.5 block">Check-in Period</label>
                  <select 
                    value={checkInPeriod} 
                    onChange={(e) => setCheckInPeriod(e.target.value as "30d" | "90d" | "180d" | "adhoc")}
                    className="input-field"
                  >
                    <option value="30d">30-day Review</option>
                    <option value="90d">90-day Review</option>
                    <option value="180d">180-day Review</option>
                    <option value="adhoc">Ad-hoc Check-in</option>
                  </select>
                </div>
                <div>
                  <label className="text-xs text-on-surface-muted uppercase mb-1.5 block">Outcome Verdict</label>
                  <div className="flex gap-2">
                    {(["correct", "partially_correct", "incorrect"] as const).map((v) => (
                      <button
                        key={v}
                        type="button"
                        onClick={() => setOutcomeVerdict(v)}
                        className={`flex-1 py-2 rounded-lg text-[10px] font-bold uppercase transition-all border ${
                          outcomeVerdict === v ? "bg-primary/20 border-primary text-primary-light" : "bg-white/[0.04] border-transparent text-on-surface-muted"
                        }`}
                      >
                        {v.replace("_", " ")}
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              <div>
                <label className="text-xs text-on-surface-muted uppercase mb-1.5 block">What actually happened?</label>
                <textarea 
                  value={outcomeDesc}
                  onChange={e => setOutcomeDesc(e.target.value)}
                  placeholder="Summary of the real-world results..."
                  className="input-field min-h-[80px] py-3"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-xs text-on-surface-muted uppercase mb-1.5 block text-success">What we got right</label>
                  <textarea 
                    value={whatRight}
                    onChange={e => setWhatRight(e.target.value)}
                    className="input-field min-h-[80px] py-3 text-xs"
                  />
                </div>
                <div>
                  <label className="text-xs text-on-surface-muted uppercase mb-1.5 block text-danger-light">What we missed</label>
                  <textarea 
                    value={whatMissed}
                    onChange={e => setWhatMissed(e.target.value)}
                    className="input-field min-h-[80px] py-3 text-xs"
                  />
                </div>
              </div>

              {decision.key_assumptions && decision.key_assumptions.length > 0 && (
                <div>
                  <label className="text-xs text-on-surface-muted uppercase mb-2 block">Assumptions that failed</label>
                  <div className="flex flex-wrap gap-2">
                    {(decision.key_assumptions as DecisionAssumption[]).map((a, i) => (
                      <button
                        key={i}
                        type="button"
                        onClick={() => toggleAssumption(a.text || a.description || "")}
                        className={`px-3 py-1.5 rounded-full text-[10px] font-medium border transition-all ${
                          failedAssumptions.includes(a.text || a.description || "") 
                            ? "bg-danger/20 border-danger text-danger-light" 
                            : "bg-white/[0.04] border-white/[0.08] text-on-surface-muted"
                        }`}
                      >
                        {a.text || a.description}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              <div>
                <label className="text-xs text-on-surface-muted uppercase mb-1.5 block text-primary-light">Lessons Learned</label>
                <textarea 
                  value={lessons}
                  onChange={e => setLessons(e.target.value)}
                  placeholder="What should we do differently next time?"
                  className="input-field min-h-[80px] py-3 text-xs"
                />
              </div>

              <div className="flex gap-3 pt-4 border-t border-white/[0.06]">
                <button type="button" onClick={() => setIsRecordingOutcome(false)} className="btn-ghost flex-1">Cancel</button>
                <button type="submit" disabled={recordOutcomeMutation.isPending} className="btn-primary flex-1 py-3">
                  {recordOutcomeMutation.isPending ? "Syncing..." : "Submit Outcome Check-in"}
                </button>
              </div>
            </form>
          </motion.div>
        </div>
      )}

      <div className="grid grid-cols-3 gap-6">
        {/* Main Content */}
        <div className="col-span-2 space-y-6">
          <motion.div variants={fadeUp} className="glass-card p-6">
            <h3 className="text-label-sm text-on-surface-muted uppercase tracking-widest mb-3">Context & Description</h3>
            <p className="text-sm text-on-surface-variant leading-relaxed">{decision.description}</p>
          </motion.div>

          <motion.div variants={fadeUp}>
            <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
              <Target className="w-5 h-5 text-secondary" /> Options Considered
            </h2>
            <div className="grid grid-cols-2 gap-4">
              {(decision.options_considered as DecisionOption[]).map((opt, i: number) => (
                <div key={i} className={`glass-card p-5 ${opt.chosen ? "border border-success/30" : ""}`}>
                  <div className="flex items-center justify-between mb-3">
                    <h3 className="text-sm font-semibold text-white">{opt.name || opt.title}</h3>
                    {opt.chosen && <span className="badge-green text-xs">Chosen</span>}
                  </div>
                  <div className="space-y-2 text-xs">
                    {(opt.pros || []).length > 0 && (
                      <ul className="space-y-1 text-on-surface-variant">
                        {opt.pros!.map((p, j) => <li key={j} className="flex items-center gap-1"><CheckCircle2 className="w-3 h-3 text-success" />{p}</li>)}
                      </ul>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </motion.div>

          <motion.div variants={fadeUp}>
            <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
              <AlertTriangle className="w-5 h-5 text-accent-light" /> Key Assumptions
            </h2>
            <div className="glass-card divide-y divide-white/[0.04]">
              {decision.key_assumptions?.length > 0 ? (
                (decision.key_assumptions as DecisionAssumption[]).map((a, i: number) => (
                  <div key={i} className="px-6 py-4 flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      {a.failed ? (
                        <XCircle className="w-5 h-5 text-danger shrink-0" />
                      ) : (
                        <CheckCircle2 className="w-5 h-5 text-success shrink-0" />
                      )}
                      <span className={`text-sm ${a.failed ? "text-danger-light line-through" : "text-on-surface-variant"}`}>{a.text || a.description}</span>
                    </div>
                  </div>
                ))
              ) : (
                <div className="px-6 py-4 text-sm text-on-surface-muted">No assumptions recorded.</div>
              )}
            </div>
          </motion.div>

          {decision.dissenting_views?.length > 0 && (
            <motion.div variants={fadeUp}>
              <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
                <Brain className="w-5 h-5 text-secondary" /> Dissenting Views Captured
              </h2>
              <div className="space-y-3">
                {(decision.dissenting_views as DecisionDissent[]).map((view, i: number) => (
                  <div key={i} className="glass-card p-4 border-l-2 border-secondary/30">
                    <p className="text-sm text-on-surface-variant italic">
                      &ldquo;{typeof view === "string" ? view : (view.text || "")}&rdquo;
                    </p>
                  </div>
                ))}
              </div>
            </motion.div>
          )}

          <motion.div variants={fadeUp}>
            <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
              <BarChart3 className="w-5 h-5 text-primary-light" /> Outcome Check-ins
            </h2>
            {decision.outcomes?.length > 0 ? (
              decision.outcomes.map((o, i: number) => (
                <div key={i} className="glass-card p-5 mb-3">
                  <div className="flex items-center justify-between mb-2">
                    <span className="badge-amber text-xs">{o.check_in_period} check-in</span>
                    <span className="text-xs text-on-surface-muted">{new Date(o.recorded_at).toLocaleDateString()}</span>
                  </div>
                  <p className="text-sm text-on-surface-variant">{o.outcome_description}</p>
                </div>
              ))
            ) : (
              <div className="glass-card p-8 text-center text-on-surface-muted mb-4">
                No check-ins recorded yet.
              </div>
            )}
            <button 
              onClick={() => setIsRecordingOutcome(true)}
              className="btn-primary w-full flex items-center justify-center gap-2 py-3"
            >
              <FileText className="w-4 h-4" /> Record Outcome Check-in
            </button>
          </motion.div>
        </div>

        {/* Sidebar */}
        <motion.div variants={fadeUp} className="space-y-6">
          <div className="glass-card p-5 text-center">
            <h3 className="text-sm font-semibold text-white mb-4">Team Confidence</h3>
            <div className="relative w-32 h-32 mx-auto mb-4">
              <svg viewBox="0 0 100 100" className="w-full h-full -rotate-90">
                <circle cx="50" cy="50" r="42" fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="8" />
                <circle 
                  cx="50" cy="50" r="42" fill="none" stroke="url(#confGrad)" strokeWidth="8" strokeLinecap="round"
                  strokeDasharray={`${(decision.team_confidence || 0) * 100 * 2.64} ${100 * 2.64}`} 
                />
                <defs><linearGradient id="confGrad"><stop offset="0%" stopColor="#6C5CE7" /><stop offset="100%" stopColor="#00D2FF" /></linearGradient></defs>
              </svg>
              <div className="absolute inset-0 flex flex-col items-center justify-center">
                <span className="text-3xl font-bold text-white">{Math.round((decision.team_confidence || 0) * 100)}%</span>
              </div>
            </div>
          </div>

          <div className="glass-card p-5">
            <h3 className="text-sm font-semibold text-white mb-4">Check-in Schedule</h3>
            <div className="space-y-4">
              {[
                { label: "30-day Review", date: decision.check_in_30d_at, id: '30d' },
                { label: "90-day Review", date: decision.check_in_90d_at, id: '90d' },
                { label: "180-day Review", date: decision.check_in_180d_at, id: '180d' },
              ].map((c, i) => {
                const isDone = decision.outcomes?.some((o) => o.check_in_period === c.id);
                return (
                  <div key={i} className="flex items-center justify-between text-sm">
                    <div className="flex items-center gap-3">
                      {isDone ? <CheckCircle2 className="w-4 h-4 text-success" /> : <Clock className="w-4 h-4 text-on-surface-muted" />}
                      <span className={isDone ? "text-on-surface-variant" : "text-white"}>{c.label}</span>
                    </div>
                    <span className="text-xs text-on-surface-muted">{c.date ? new Date(c.date).toLocaleDateString() : 'TBD'}</span>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="glass-card p-5 border border-primary/20">
            <div className="flex items-center gap-2 mb-3">
              <Sparkles className="w-4 h-4 text-primary-light" />
              <h3 className="text-sm font-semibold text-white">Quorum Insights</h3>
            </div>
            <p className="text-xs text-on-surface-variant leading-relaxed mb-4">
              This decision shows high confidence but low dissent capture. Consider if silencing occurred during the meeting.
            </p>
            <Link href={`/meetings/${decision.meeting_id}/report`} className="text-xs text-secondary hover:underline flex items-center gap-1">
              View original meeting report <ChevronRight className="w-3 h-3" />
            </Link>
          </div>

          {/* Related Decisions */}
          {relatedDecisions?.data?.length > 0 && (
            <div className="glass-card p-5">
              <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
                <Target className="w-4 h-4 text-secondary" /> Related Decisions
              </h3>
              <div className="space-y-4">
                {relatedDecisions.data.map((rel: any, i: number) => (
                  <Link href={`/decisions/${rel.id}`} key={i} className="block group">
                    <p className="text-xs font-medium text-white group-hover:text-primary-light transition-colors line-clamp-2 mb-1">{rel.title}</p>
                    <div className="flex items-center justify-between text-[10px] text-on-surface-muted">
                      <span>{rel.domain}</span>
                      <span className="text-success">{Math.round((rel.score || 0) * 100)}% match</span>
                    </div>
                  </Link>
                ))}
              </div>
            </div>
          )}
        </motion.div>
      </div>
    </motion.div>
  );
}
