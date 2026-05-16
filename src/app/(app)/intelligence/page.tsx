"use client";

import { motion } from "framer-motion";
import { queries, mutations } from "@/lib/api";
import { useQuery, useMutation } from "@tanstack/react-query";
import {
  Brain, TrendingUp, Target, AlertTriangle,
  Radar, Eye, Sparkles, Clock, Users
} from "lucide-react";

const fadeUp = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.4 } },
};

const trendData = [
  { month: "Dec", value: 61 },
  { month: "Jan", value: 59 },
  { month: "Feb", value: 63 },
  { month: "Mar", value: 65 },
  { month: "Apr", value: 66 },
  { month: "May", value: 68 },
];

export default function IntelligencePage() {
  const { data: profile, isLoading, refetch } = useQuery({
    queryKey: ["intelligence"],
    queryFn: queries.getIntelligenceProfile,
  });

  const refreshMutation = useMutation({
    mutationFn: mutations.refreshIntelligence,
    onSuccess: () => refetch(),
  });

  const handleRefresh = () => {
    refreshMutation.mutate();
  };

  if (isLoading) {
    return <div className="text-center p-10 text-on-surface-muted">Loading intelligence profile...</div>;
  }

  if (!profile) {
    return <div className="text-center p-10 text-on-surface-muted">Intelligence profile not available.</div>;
  }

  const metrics = [
    { label: "Decision Accuracy", value: profile.overall_accuracy_score ? `${profile.overall_accuracy_score}%` : "N/A", change: "+4% vs last quarter", icon: Target, color: "text-success" },
    { label: "Avg Survey Response", value: `${profile.meeting_health.avg_survey_response_rate}%`, change: "Stable", icon: Users, color: "text-secondary" },
    { label: "Groupthink Interventions", value: profile.meeting_health.groupthink_frequency_score.toString(), sub: "14 actioned", icon: AlertTriangle, color: "text-accent-light" },
    { label: "HiPPO Alerts Delivered", value: profile.meeting_health.hippo_frequency_score.toString(), sub: "18% improvement", icon: Brain, color: "text-primary-light" },
  ];

  const radarData = Object.entries(profile.domain_accuracy).map(([domain, value]) => ({
    domain,
    value: value as number,
    weak: (value as number) < 60
  }));
  const patterns = profile.identified_patterns as Array<Record<string, unknown>>;

  return (
    <motion.div initial="hidden" animate="visible" variants={{ visible: { transition: { staggerChildren: 0.08 } } }}>
      {/* Header */}
      <motion.div variants={fadeUp} className="flex items-start justify-between mb-8">
        <div>
          <h1 className="text-headline-lg text-white flex items-center gap-3">
            <Brain className="w-7 h-7 text-primary-light" />
            Group Intelligence Profile
          </h1>
          <p className="text-body-sm text-on-surface-muted mt-1">
            Acme Corp Engineering • Based on {profile.total_decisions_tracked} tracked decisions
          </p>
        </div>
        <div className="flex gap-3">
          <button 
            onClick={handleRefresh}
            disabled={refreshMutation.isPending}
            className="btn-primary text-sm flex items-center gap-2"
          >
            {refreshMutation.isPending ? (
              <Sparkles className="w-4 h-4 animate-spin" />
            ) : (
              <Sparkles className="w-4 h-4" />
            )}
            {refreshMutation.isPending ? "Refreshing..." : "Refresh Intelligence"}
          </button>
          <select className="input-field w-40 py-2 text-sm">
            <option>Last 6 months</option>
            <option>Last 3 months</option>
            <option>Last year</option>
          </select>
        </div>
      </motion.div>

      {/* Metrics Row */}
      <motion.div variants={fadeUp} className="grid grid-cols-4 gap-5 mb-8">
        {metrics.map((m, i) => (
          <div key={i} className="stat-card">
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm text-on-surface-muted">{m.label}</span>
              <m.icon className={`w-5 h-5 ${m.color}`} />
            </div>
            <p className="text-3xl font-bold text-white">{m.value}</p>
            <p className={`text-xs mt-1 ${m.color}`}>{m.change || m.sub}</p>
          </div>
        ))}
      </motion.div>

      <div className="grid grid-cols-5 gap-6 mb-8">
        {/* Radar Chart — Decision Accuracy by Domain */}
        <motion.div variants={fadeUp} className="col-span-3 glass-card p-6">
          <h3 className="text-headline-sm text-white mb-6 flex items-center gap-2">
            <Radar className="w-5 h-5 text-secondary" /> Decision Accuracy by Domain
          </h3>
          
          {/* Radar Visualization */}
          <div className="flex justify-center mb-6">
            <svg viewBox="0 0 400 400" className="w-80 h-80">
              {/* Grid circles */}
              {[20, 40, 60, 80, 100].map((r, i) => (
                <circle key={i} cx="200" cy="200" r={r * 1.5} fill="none" stroke="rgba(255,255,255,0.04)" strokeWidth="1" />
              ))}
              {/* Axis lines */}
              {radarData.map((_, i) => {
                const angle = (Math.PI * 2 * i) / radarData.length - Math.PI / 2;
                const x = 200 + Math.cos(angle) * 150;
                const y = 200 + Math.sin(angle) * 150;
                return <line key={i} x1="200" y1="200" x2={x} y2={y} stroke="rgba(255,255,255,0.06)" strokeWidth="1" />;
              })}
              {/* Data polygon */}
              <polygon
                points={radarData.map((d, i) => {
                  const angle = (Math.PI * 2 * i) / radarData.length - Math.PI / 2;
                  const r = (d.value / 100) * 150;
                  return `${200 + Math.cos(angle) * r},${200 + Math.sin(angle) * r}`;
                }).join(" ")}
                fill="url(#radarGradient)"
                stroke="#6C5CE7"
                strokeWidth="2"
                opacity="0.8"
              />
              <defs>
                <linearGradient id="radarGradient" x1="0%" y1="0%" x2="100%" y2="100%">
                  <stop offset="0%" stopColor="#6C5CE7" stopOpacity="0.3" />
                  <stop offset="100%" stopColor="#00D2FF" stopOpacity="0.1" />
                </linearGradient>
              </defs>
              {/* Data points with labels */}
              {radarData.map((d, i) => {
                const angle = (Math.PI * 2 * i) / radarData.length - Math.PI / 2;
                const r = (d.value / 100) * 150;
                const x = 200 + Math.cos(angle) * r;
                const y = 200 + Math.sin(angle) * r;
                const lx = 200 + Math.cos(angle) * 175;
                const ly = 200 + Math.sin(angle) * 175;
                return (
                  <g key={i}>
                    <circle cx={x} cy={y} r="5" fill={d.weak ? "#FF5252" : "#6C5CE7"} />
                    <circle cx={x} cy={y} r="8" fill={d.weak ? "#FF5252" : "#6C5CE7"} opacity="0.3" />
                    <text x={lx} y={ly} textAnchor="middle" dominantBaseline="middle" fill={d.weak ? "#FF5252" : "#C8C4D7"} fontSize="11" fontFamily="Inter">
                      {d.domain}
                    </text>
                    <text x={lx} y={ly + 14} textAnchor="middle" fill={d.weak ? "#FF5252" : "#928EA0"} fontSize="10" fontFamily="Inter" fontWeight="600">
                      {d.value}%
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>
        </motion.div>

        {/* Blind Spots */}
        <motion.div variants={fadeUp} className="col-span-2 space-y-4">
          <h3 className="text-headline-sm text-white flex items-center gap-2">
            <Eye className="w-5 h-5 text-accent" /> Identified Patterns
          </h3>

          {patterns.map((pattern, i: number) => {
            const type = pattern.type === "blind_spot" ? "blind_spot" : "other";
            const title = String(pattern.title ?? "Untitled Pattern");
            const description = String(pattern.description ?? "");
            const accuracy = pattern.accuracy ? String(pattern.accuracy) : "";
            return (
            <div key={i} className={`glass-card p-5 border-l-2 ${type === 'blind_spot' ? 'border-danger' : 'border-primary'}`}>
              <div className="flex items-center gap-2 mb-2">
                {type === 'blind_spot' ? <Clock className="w-4 h-4 text-danger" /> : <TrendingUp className="w-4 h-4 text-primary-light" />}
                <h4 className="text-sm font-semibold text-white">{title}</h4>
                {accuracy && <span className="badge-red text-xs">{accuracy} accuracy</span>}
              </div>
              <p className="text-xs text-on-surface-variant leading-relaxed">
                {description}
              </p>
            </div>
          )})}

          {(!profile.identified_patterns || profile.identified_patterns.length === 0) && (
             <div className="text-sm text-on-surface-muted">No patterns identified yet.</div>
          )}

        </motion.div>
      </div>

      {/* Accuracy Trend */}
      <motion.div variants={fadeUp} className="glass-card p-6">
        <h3 className="text-headline-sm text-white mb-6 flex items-center gap-2">
          <TrendingUp className="w-5 h-5 text-success" /> Decision Accuracy Over Time
        </h3>
        <div className="h-48 flex items-end gap-4">
          {trendData.map((d, i) => (
            <div key={i} className="flex-1 flex flex-col items-center gap-2">
              <span className="text-xs font-mono text-on-surface-muted">{d.value}%</span>
              <div className="w-full relative" style={{ height: `${d.value * 1.8}px` }}>
                <div className="absolute inset-0 rounded-t-md bg-gradient-to-t from-primary/40 to-secondary/20" />
              </div>
              <span className="text-xs text-on-surface-muted">{d.month}</span>
            </div>
          ))}
        </div>
        <div className="flex items-center gap-4 mt-4 pt-4 border-t border-white/[0.04] text-xs text-on-surface-muted">
          <span className="flex items-center gap-1"><Sparkles className="w-3 h-3 text-primary-light" /> Pattern Detector activated in Feb</span>
          <span className="flex items-center gap-1"><Brain className="w-3 h-3 text-secondary" /> Groupthink detection launched in Mar</span>
        </div>
      </motion.div>
    </motion.div>
  );
}
