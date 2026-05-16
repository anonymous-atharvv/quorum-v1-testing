"use client";

import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import {
  Sparkles, Zap, AlertTriangle, Mic, Video,
  Clock, MessageSquare, Flag, Volume2, StopCircle, Activity, Target
} from "lucide-react";
import { useState, useEffect, useRef } from "react";
import { getWebSocketBaseUrl, queries, mutations } from "@/lib/api";
import { useQuery } from "@tanstack/react-query";
import { toast } from "sonner";

const fadeUp = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.4 } },
};

const speakers: LiveSpeaker[] = [
  { id: "A", pct: 0.42, color: "#FFAB00", label: "Speaker A" },
  { id: "B", pct: 0.22, color: "#6C5CE7", label: "Speaker B" },
  { id: "C", pct: 0.18, color: "#00D2FF", label: "Speaker C" },
  { id: "D", pct: 0.12, color: "#00C853", label: "Speaker D" },
  { id: "E", pct: 0.06, color: "#FF5252", label: "Speaker E" },
];

type LiveSpeaker = {
  hash?: string;
  id?: string;
  label: string;
  pct?: number;
  color?: string;
};

type IntelligenceAlert = {
  type: string;
  urgency?: string;
  message: string;
  suggested_question?: string;
};

type TranscriptChunk = {
  speaker_label: string;
  text: string;
};

export default function LiveMeetingPage({ params }: { params: { id: string } }) {
  const id = params.id;
  const router = useRouter();
  const [elapsed, setElapsed] = useState(34 * 60 + 22);

  const { data: meeting } = useQuery({
    queryKey: ["meeting", id],
    queryFn: () => queries.getMeeting(id),
  });

  const wsRef = useRef<WebSocket | null>(null);
  const [liveSpeakers, setLiveSpeakers] = useState<LiveSpeaker[]>([]);
  const [alerts, setAlerts] = useState<IntelligenceAlert[]>([]);
  const [transcript, setTranscript] = useState<TranscriptChunk[]>([]);
  const [connectionStatus, setConnectionStatus] = useState<"connecting" | "connected" | "disconnected">("connecting");

  useEffect(() => {
    const timer = setInterval(() => setElapsed((prev) => prev + 1), 1000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    let ws: WebSocket | null = null;
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
    let pingTimer: ReturnType<typeof setInterval> | null = null;
    let retries = 0;
    const MAX_RETRIES = 20;
    const MAX_BACKOFF = 30000;

    function connect() {
      const token =
        typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
      const wsBase = getWebSocketBaseUrl();
      const wsUrl = `${wsBase}/api/v1/meetings/${id}/session/stream${
        token ? `?token=${encodeURIComponent(token)}` : ""
      }`;

      ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        setConnectionStatus("connected");
        retries = 0;

        pingTimer = setInterval(() => {
          if (ws?.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({ type: "ping" }));
          }
        }, 25000);
      };

      ws.onmessage = (event) => {
        const message = JSON.parse(event.data) as {
          type: string;
          data: LiveSpeaker[] | IntelligenceAlert | TranscriptChunk;
        };

        if (message.type === "speaking_update") {
          const payload = message.data as { distribution?: LiveSpeaker[] };
          setLiveSpeakers(payload.distribution || []);
        } else if (message.type === "intelligence_alert") {
          setAlerts((prev) => [message.data as IntelligenceAlert, ...prev]);
        } else if (message.type === "transcript_chunk") {
          setTranscript((prev) => [...prev, message.data as TranscriptChunk]);
        } else if (message.type === "session_ended") {
          router.push(`/meetings/${id}/report`);
        }
      };

      ws.onclose = () => {
        setConnectionStatus("disconnected");
        if (pingTimer) clearInterval(pingTimer);

        if (retries < MAX_RETRIES) {
          const delay = Math.min(1000 * Math.pow(2, retries), MAX_BACKOFF);
          retries++;
          reconnectTimer = setTimeout(connect, delay);
        }
      };

      ws.onerror = () => {
        ws?.close();
      };
    }

    connect();

    return () => {
      if (pingTimer) clearInterval(pingTimer);
      if (reconnectTimer) clearTimeout(reconnectTimer);
      ws?.close();
      wsRef.current = null;
    };
  }, [id, router]);

  const handleMarkDecision = () => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({
        type: "mark_decision",
        title: "Flagged from UI",
        timestamp: Math.floor(Date.now() / 1000)
      }));
    }
  };

  const handleEndSession = async () => {
    try {
      await mutations.endMeeting(id);
      toast.success("Live session ended successfully!");
      router.push(`/meetings/${id}/report`);
    } catch (err) {
      console.error("Failed to end session:", err);
      toast.error("Failed to cleanly end session. Redirecting to report.");
      router.push(`/meetings/${id}/report`);
    }
  };

  const formatTime = (s: number) => {
    const m = Math.floor(s / 60);
    const sec = s % 60;
    return `${m}:${sec.toString().padStart(2, "0")}`;
  };

  return (
    <div className="fixed inset-0 bg-surface-dim flex">
      {/* Meeting Area — Left */}
      <div className="flex-1 flex flex-col">
        {/* Video Grid Placeholder */}
        <div className="flex-1 bg-black/30 flex items-center justify-center relative">
          <div className="grid grid-cols-3 gap-3 p-6 max-w-4xl w-full">
            {["Alex J.", "Sarah C.", "Michael P.", "Jennifer W.", "David K.", "Lisa A."].map((name, i) => (
              <div key={i} className="aspect-video bg-surface-container rounded-lg flex items-center justify-center border border-white/[0.04]">
                <div className="text-center">
                  <div className="w-12 h-12 rounded-full bg-gradient-primary mx-auto mb-2 flex items-center justify-center text-white font-bold">
                    {name.split(" ").map(n => n[0]).join("")}
                  </div>
                  <p className="text-sm text-on-surface-variant">{name}</p>
                </div>
              </div>
            ))}
          </div>

          {/* Meeting Controls */}
          <div className="absolute bottom-6 left-1/2 -translate-x-1/2 glass-card px-6 py-3 flex items-center gap-4">
            <button className="p-2.5 rounded-full bg-white/[0.06] hover:bg-white/[0.12] text-white transition-colors"><Mic className="w-5 h-5" /></button>
            <button className="p-2.5 rounded-full bg-white/[0.06] hover:bg-white/[0.12] text-white transition-colors"><Video className="w-5 h-5" /></button>
            <button 
              onClick={handleEndSession}
              className="p-2.5 rounded-full bg-danger hover:bg-danger/80 text-white transition-colors"
            >
              <StopCircle className="w-5 h-5" />
            </button>
          </div>
        </div>
      </div>        {/* Intelligence Sidebar — Right */}
      <motion.div
        className="w-[420px] bg-surface/95 backdrop-blur-xl border-l border-white/[0.06] flex flex-col overflow-hidden"
        initial="hidden"
        animate="visible"
        variants={{ visible: { transition: { staggerChildren: 0.1 } } }}
      >
        {/* Sidebar Header */}
        <motion.div variants={fadeUp} className="p-5 border-b border-white/[0.06]">
          <div className="flex items-center gap-2 mb-2">
            <div className="w-7 h-7 rounded-md bg-gradient-primary flex items-center justify-center ai-indicator">
              <Sparkles className="w-3.5 h-3.5 text-white" />
            </div>
            <span className="font-bold text-white">Quorum Intelligence</span>
            <div className="ml-auto flex items-center gap-1.5">
              <span className={`w-2 h-2 rounded-full ${connectionStatus === "connected" ? "bg-success animate-pulse" : "bg-danger"}`} />
              <span className={`text-xs ${connectionStatus === "connected" ? "text-success" : "text-danger"}`}>
                {connectionStatus === "connected" ? "Live" : "Disconnected"}
              </span>
            </div>
          </div>
          <p className="text-sm text-white font-medium">{meeting?.title || "Loading..."}</p>
          <div className="flex items-center gap-4 mt-2 text-xs text-on-surface-muted">
            <span className="flex items-center gap-1 font-mono text-white"><Clock className="w-3 h-3" /> {formatTime(elapsed)}</span>
            <span>Recording: <span className="text-success">Active</span></span>
            <span className="flex items-center gap-1"><Activity className="w-3 h-3 text-success" /> AI Listening</span>
          </div>

          {/* Participant Link Feature */}
          <div className="mt-4 flex items-center justify-between bg-primary/10 border border-primary/20 rounded-md px-3 py-2">
            <span className="text-xs text-primary-light font-medium">Participant Anonymous View</span>
            <button 
              onClick={() => {
                navigator.clipboard.writeText(`${window.location.origin}/live/${id}`);
                toast.success("Participant live view link copied!");
              }}
              className="text-xs text-primary-light hover:text-white transition-colors underline"
            >
              Copy Link
            </button>
          </div>
        </motion.div>

        {/* Scrollable Content */}
        <div className="flex-1 overflow-y-auto p-5 space-y-5">
          {/* Agenda Tracker */}
          {meeting?.agenda_items && meeting.agenda_items.length > 0 && (
            <motion.div variants={fadeUp}>
              <h3 className="text-label-sm text-on-surface-muted uppercase tracking-widest mb-3 flex items-center gap-1.5">
                <Target className="w-3.5 h-3.5" /> Agenda Progress
              </h3>
              <div className="space-y-3">
                {meeting.agenda_items.map((item: any, idx: number) => {
                  const isActive = idx === 0; // Simplified logic: assuming first item is active for demo
                  return (
                    <div key={idx} className={`flex items-start gap-3 p-3 rounded-lg border ${isActive ? "bg-white/[0.04] border-white/[0.1] shadow-inner" : "border-transparent opacity-60"}`}>
                      <div className={`w-5 h-5 rounded-full flex items-center justify-center shrink-0 mt-0.5 text-[10px] font-bold ${isActive ? "bg-primary text-white" : "bg-white/[0.08] text-on-surface-muted"}`}>
                        {idx + 1}
                      </div>
                      <div>
                        <p className={`text-sm ${isActive ? "text-white font-medium" : "text-on-surface-variant"}`}>{item.title}</p>
                        <p className="text-xs text-on-surface-muted mt-0.5">{item.duration_mins} mins</p>
                      </div>
                    </div>
                  );
                })}
              </div>
            </motion.div>
          )}

          {/* Speaking Distribution */}
          <motion.div variants={fadeUp}>
            <h3 className="text-label-sm text-on-surface-muted uppercase tracking-widest mb-3 flex items-center gap-1.5">
              <Volume2 className="w-3.5 h-3.5" /> Speaking Distribution
            </h3>
            <div className="space-y-2.5">
              {(liveSpeakers.length > 0 ? liveSpeakers : speakers).map((s) => (
                <div key={s.hash || s.id} className="flex items-center gap-3">
                  <span className="text-xs text-on-surface-muted w-16 truncate">{s.label}</span>
                  <div className="flex-1 h-3 bg-white/[0.04] rounded-full overflow-hidden">
                    <motion.div
                      className="h-full rounded-full"
                      style={{ backgroundColor: s.color || "#6C5CE7" }}
                      initial={{ width: 0 }}
                      animate={{ width: `${(s.pct || 0) * 100}%` }}
                      transition={{ duration: 1 }}
                    />
                  </div>
                  <span className={`text-xs font-mono w-8 text-right ${(s.pct || 0) > 0.35 ? "text-accent font-bold" : (s.pct || 0) < 0.1 ? "text-danger" : "text-on-surface-muted"}`}>
                    {Math.round((s.pct || 0) * 100)}%
                  </span>
                </div>
              ))}
            </div>
          </motion.div>

          {/* Active Alerts */}
          <motion.div variants={fadeUp}>
            <h3 className="text-label-sm text-on-surface-muted uppercase tracking-widest mb-3 flex items-center gap-1.5">
              <AlertTriangle className="w-3.5 h-3.5" /> Active Alerts
            </h3>

            {alerts.length === 0 && (
              <div className="text-xs text-on-surface-muted italic px-2">No active alerts. AI is listening for groupthink...</div>
            )}

            {alerts.map((alert, i: number) => (
              <div key={i} className={`glass-card p-4 border mb-3 ${alert.type === 'hippo' ? 'border-accent/30' : 'border-primary/20'} animate-glow-pulse`} style={{ "--tw-shadow-color": "rgba(255, 171, 0, 0.15)" } as Record<string, string>}>
                <div className="flex items-center gap-2 mb-2">
                  <Zap className={`w-4 h-4 ${alert.type === 'hippo' ? 'text-accent' : 'text-primary-light'}`} />
                  <span className="text-sm font-semibold text-white uppercase">{alert.type} Alert</span>
                  <span className="badge-amber text-xs ml-auto uppercase">{alert.urgency}</span>
                </div>
                <p className="text-xs text-on-surface-variant mb-3">
                  {alert.message}
                  {alert.suggested_question && (
                    <span className="text-white italic block mt-1">&ldquo;{alert.suggested_question}&rdquo;</span>
                  )}
                </p>
                <div className="flex gap-2">
                  <button className="text-xs px-3 py-1.5 rounded bg-white/[0.04] text-on-surface-muted hover:bg-white/[0.08] transition-colors">Dismiss</button>
                </div>
              </div>
            ))}
          </motion.div>

          {/* Transcript Summary */}
          <motion.div variants={fadeUp}>
            <h3 className="text-label-sm text-on-surface-muted uppercase tracking-widest mb-3 flex items-center gap-1.5">
              <MessageSquare className="w-3.5 h-3.5" /> Live Transcript
            </h3>
            <div className="glass-card p-4 h-[200px] overflow-y-auto flex flex-col-reverse">
              <div className="space-y-3">
                {transcript.map((chunk, i: number) => (
                  <div key={i} className="text-xs">
                    <span className="text-primary-light font-bold mr-2">{chunk.speaker_label}:</span>
                    <span className="text-on-surface-variant">{chunk.text}</span>
                  </div>
                ))}
                {transcript.length === 0 && <p className="text-xs text-on-surface-muted italic">Waiting for transcript...</p>}
              </div>
            </div>
          </motion.div>
        </div>

        {/* Bottom Actions */}
        <div className="p-4 border-t border-white/[0.06] flex gap-2">
          <button 
            onClick={handleMarkDecision}
            className="btn-primary flex-1 text-sm py-2.5 flex items-center justify-center gap-2"
          >
            <Flag className="w-4 h-4" /> Flag Decision Point
          </button>
          <button 
            onClick={handleEndSession}
            className="btn-ghost text-sm py-2.5 px-4"
          >
            End Session
          </button>
        </div>
      </motion.div>
    </div>
  );
}
