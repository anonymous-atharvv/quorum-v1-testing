"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { useQuery } from "@tanstack/react-query";
import {
  Search, Target, Clock, CheckCircle2, Sparkles, BarChart3
} from "lucide-react";
import { DecisionResponse, queries } from "@/lib/api";

const fadeUp = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.4 } },
};

const filters = ["All", "On Track", "At Risk", "Missed", "Exceeded", "Pending Review"];

export default function DecisionsPage() {
  const { data: decisionsData, isLoading } = useQuery({
    queryKey: ["decisions"],
    queryFn: () => queries.getDecisions(),
  });

  const decisions = decisionsData?.data || [];

  return (
    <motion.div initial="hidden" animate="visible" variants={{ visible: { transition: { staggerChildren: 0.08 } } }}>
      {/* Header */}
      <motion.div variants={fadeUp} className="flex items-start justify-between mb-8">
        <div>
          <h1 className="text-headline-lg text-white flex items-center gap-3">
            <Target className="w-7 h-7 text-secondary" />
            Decision Library
          </h1>
          <p className="text-body-sm text-on-surface-muted mt-1">{decisions.length} decisions tracked</p>
        </div>
        <Link href="/intelligence" className="btn-ghost text-sm flex items-center gap-1.5">
          <BarChart3 className="w-4 h-4" /> Intelligence Profile
        </Link>
      </motion.div>

      {/* Search & Filters */}
      <motion.div variants={fadeUp} className="mb-6 space-y-4">
        <div className="relative max-w-xl">
          <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-on-surface-muted" />
          <Sparkles className="absolute right-4 top-1/2 -translate-y-1/2 w-4 h-4 text-primary-light opacity-50" />
          <input
            type="text"
            placeholder="Search decisions by title, domain, or keyword..."
            className="input-field pl-12 pr-10 py-3.5 text-base"
          />
        </div>
        <div className="flex gap-2">
          {filters.map((f, i) => (
            <button
              key={f}
              className={`px-4 py-1.5 rounded-full text-sm font-medium transition-all ${
                i === 0
                  ? "bg-primary/20 text-primary-light border border-primary/30"
                  : "text-on-surface-muted hover:text-white hover:bg-white/[0.04] border border-transparent"
              }`}
            >
              {f}
            </button>
          ))}
        </div>
      </motion.div>

      {/* Decision Cards Grid */}
      <motion.div variants={fadeUp} className="grid grid-cols-2 gap-5">
        {isLoading ? (
          <div className="col-span-2 text-center p-10 text-on-surface-muted">Loading decisions...</div>
        ) : decisions.length === 0 ? (
          <div className="col-span-2 text-center p-10 glass-card">
            <div className="w-16 h-16 rounded-full bg-white/[0.04] flex items-center justify-center mx-auto mb-4">
              <Target className="w-8 h-8 text-on-surface-muted" />
            </div>
            <h3 className="text-lg font-medium text-white mb-1">No decisions tracked yet</h3>
            <p className="text-sm text-on-surface-muted">Decisions are captured during meetings or can be added manually.</p>
          </div>
        ) : (
          decisions.map((d: DecisionResponse) => (
            <Link href={`/decisions/${d.id}`} key={d.id} className="glass-card-hover p-6 block">
              <div className="flex items-start justify-between mb-3">
                <div className="flex-1">
                  <h3 className="text-base font-semibold text-white leading-snug mb-1">{d.title}</h3>
                  <p className="text-xs text-on-surface-muted">{new Date(d.created_at).toLocaleDateString()}</p>
                </div>
                <span className="badge-violet">{d.domain || "General"}</span>
              </div>

              {/* Confidence */}
              <div className="flex items-center gap-2 mb-3">
                <span className="text-xs text-on-surface-muted">Confidence:</span>
                <div className="flex gap-0.5">
                  {[...Array(10)].map((_, j) => (
                    <div key={j} className={`w-2 h-4 rounded-sm ${j < (d.team_confidence || 0) * 10 ? "bg-primary" : "bg-white/[0.06]"}`} />
                  ))}
                </div>
                <span className="text-xs font-mono text-on-surface-variant">{Math.round((d.team_confidence || 0) * 10)}/10</span>
              </div>

              {/* Outcome */}
              <div className="flex items-center gap-2 mb-3">
                <CheckCircle2 className="w-4 h-4 text-success" />
                <span className="badge-green">{d.post_mortem_status}</span>
              </div>

              {d.post_mortem_notes && (
                <p className="text-xs text-on-surface-variant bg-white/[0.02] rounded-md px-3 py-2 mb-3 border-l-2 border-primary/30">
                  {d.post_mortem_notes}
                </p>
              )}

              <div className="flex items-center justify-between text-xs text-on-surface-muted pt-3 border-t border-white/[0.04]">
                <span>{d.key_assumptions?.length || 0} key assumptions</span>
                <span className="flex items-center gap-1"><Clock className="w-3 h-3" /> Next Check-in: 30 Days</span>
              </div>
            </Link>
          ))
        )}
      </motion.div>

      {/* AI Suggestion */}
      <motion.div variants={fadeUp} className="mt-6">
        <div className="glass-card p-5 border border-primary/20 flex items-start gap-4">
          <div className="w-10 h-10 rounded-lg bg-primary/15 flex items-center justify-center shrink-0">
            <Sparkles className="w-5 h-5 text-primary-light" />
          </div>
          <div>
            <p className="text-sm font-medium text-white mb-1">AI Insight: Decision Library Health</p>
            <p className="text-xs text-on-surface-variant">
              You are capturing decisions successfully! Consider running a retroactive pattern analysis to uncover insights.
              <Link href="/intelligence" className="text-secondary ml-1 hover:underline">View Intelligence →</Link>
            </p>
          </div>
        </div>
      </motion.div>
    </motion.div>
  );
}
