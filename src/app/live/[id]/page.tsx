"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { motion } from "framer-motion";
import { Activity, Users, Shield, Sparkles } from "lucide-react";
import { getWebSocketBaseUrl } from "@/lib/api";

type LiveSpeaker = {
  hash: string;
  seconds: number;
  pct: number;
};

export default function ParticipantLiveView() {
  const { id } = useParams() as { id: string };
  const [speakers, setSpeakers] = useState<LiveSpeaker[]>([]);
  const [status, setStatus] = useState<"connecting" | "connected" | "disconnected">("connecting");

  useEffect(() => {
    let ws: WebSocket | null = null;
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
    let retries = 0;
    const MAX_RETRIES = 20;
    const MAX_BACKOFF = 30000;

    function connect() {
      const wsUrl = `${getWebSocketBaseUrl()}/api/v1/meetings/${id}/session/stream`;
      ws = new WebSocket(wsUrl);

      ws.onopen = () => {
        setStatus("connected");
        retries = 0;
      };

      ws.onclose = () => {
        setStatus("disconnected");
        if (retries < MAX_RETRIES) {
          const delay = Math.min(1000 * Math.pow(2, retries), MAX_BACKOFF);
          retries++;
          reconnectTimer = setTimeout(connect, delay);
        }
      };

      ws.onerror = () => ws?.close();

      ws.onmessage = (event) => {
        const message = JSON.parse(event.data);
        if (message.type === "speaking_update") {
          setSpeakers(message.data.distribution || []);
        }
      };
    }

    connect();

    return () => {
      if (reconnectTimer) clearTimeout(reconnectTimer);
      ws?.close();
    };
  }, [id]);

  return (
    <div className="min-h-screen bg-surface-dim flex flex-col items-center justify-center p-6">
      {/* Background */}
      <div className="fixed inset-0 pointer-events-none">
        <div className="absolute top-1/3 left-1/4 w-[400px] h-[400px] bg-primary/8 rounded-full blur-[100px]" />
        <div className="absolute bottom-1/4 right-1/3 w-[300px] h-[300px] bg-secondary/6 rounded-full blur-[100px]" />
      </div>

      <motion.div 
        className="w-full max-w-2xl z-10"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded-2xl bg-gradient-primary mb-4 shadow-lg shadow-primary/20">
            <Sparkles className="w-6 h-6 text-white" />
          </div>
          <h1 className="text-headline-md text-white mb-2">Quorum Live Insights</h1>
          <div className="flex items-center justify-center gap-2 mt-3 text-sm text-on-surface-muted">
            {status === "connected" ? (
              <span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-success animate-pulse" /> Connected securely</span>
            ) : (
              <span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-danger" /> Disconnected</span>
            )}
          </div>
        </div>

        <div className="glass-card p-8 mb-6 relative overflow-hidden">
          <h2 className="text-lg font-semibold text-white mb-6 flex items-center gap-2">
            <Activity className="w-5 h-5 text-secondary" /> Anonymous Speaking Distribution
          </h2>
          
          <div className="space-y-5">
            {speakers.length === 0 ? (
              <div className="text-center py-10 text-on-surface-muted text-sm">
                Waiting for conversation to begin...
              </div>
            ) : (
              speakers.map((s, i) => (
                <div key={i} className="flex items-center gap-4">
                  <span className="text-xs text-on-surface-muted w-20 font-mono">Speaker {i + 1}</span>
                  <div className="flex-1 h-4 bg-white/[0.04] rounded-full overflow-hidden">
                    <motion.div 
                      className={`h-full rounded-full ${s.pct > 0.4 ? "bg-primary" : "bg-secondary"}`}
                      initial={{ width: 0 }}
                      animate={{ width: `${s.pct * 100}%` }}
                      transition={{ duration: 0.5 }}
                    />
                  </div>
                  <span className="text-xs font-mono text-white w-10 text-right">{Math.round(s.pct * 100)}%</span>
                </div>
              ))
            )}
          </div>

          {/* Over-dominance warning */}
          {speakers.some(s => s.pct > 0.4) && (
            <div className="mt-8 p-4 bg-primary/10 border border-primary/20 rounded-lg flex items-start gap-3">
              <Users className="w-5 h-5 text-primary-light shrink-0 mt-0.5" />
              <div>
                <p className="text-sm font-medium text-white mb-1">Participation is skewed</p>
                <p className="text-xs text-on-surface-variant">One voice is currently dominating the conversation. Consider creating space for others to share their perspectives.</p>
              </div>
            </div>
          )}
        </div>

        <p className="text-center text-xs text-on-surface-muted flex items-center justify-center gap-1.5">
          <Shield className="w-3.5 h-3.5 text-success" />
          This view is fully anonymous. Names are not tracked or displayed.
        </p>
      </motion.div>
    </div>
  );
}
