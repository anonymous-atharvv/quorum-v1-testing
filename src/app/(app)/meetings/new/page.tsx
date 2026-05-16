"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { useMutation } from "@tanstack/react-query";
import {
  ArrowLeft, ArrowRight, Check, Plus, X, Calendar, Sparkles, Video
} from "lucide-react";
import { useState } from "react";
import { Meeting, mutations } from "@/lib/api";
import { toast } from "sonner";

const steps = [
  { label: "Meeting Details", completed: true },
  { label: "Participants", active: true },
  { label: "AI Survey Generation", completed: false },
  { label: "Review & Send", completed: false },
];

const initialParticipants = [
  { email: "sarah.chen@acmecorp.com", role: "Member" },
  { email: "michael.park@acmecorp.com", role: "Member" },
  { email: "jennifer.wu@acmecorp.com", role: "Member" },
  { email: "david.kumar@acmecorp.com", role: "Decision Maker" },
  { email: "lisa.anderson@acmecorp.com", role: "Member" },
];

type Participant = {
  email: string;
  role: string;
};

type MeetingCreatePayload = {
  title: string;
  description: string;
  scheduled_at: string;
  duration_minutes: number;
  platform: string;
  participant_emails: string[];
  agenda_items: Array<{
    title: string;
    duration_mins: number;
    type: string;
  }>;
};

export default function NewMeetingPage() {
  const router = useRouter();
  const [title, setTitle] = useState("Q3 Roadmap Prioritization");
  const [platform, setPlatform] = useState("zoom");
  const [participants, setParticipants] = useState<Participant[]>(initialParticipants);
  const [newEmail, setNewEmail] = useState("");
  const [agenda, setAgenda] = useState([
    { title: "Review Q2 learnings", duration_mins: 15 },
    { title: "Rank top 5 feature candidates", duration_mins: 30 },
    { title: "Resource allocation discussion", duration_mins: 15 },
  ]);
  const [newAgendaTitle, setNewAgendaTitle] = useState("");
  const [newAgendaMins, setNewAgendaMins] = useState(15);

  const addParticipant = () => {
    if (newEmail && newEmail.includes("@")) {
      setParticipants([...participants, { email: newEmail, role: "Member" }]);
      setNewEmail("");
    }
  };

  const addAgendaItem = () => {
    if (newAgendaTitle) {
      setAgenda([...agenda, { title: newAgendaTitle, duration_mins: newAgendaMins }]);
      setNewAgendaTitle("");
    }
  };

  const removeAgendaItem = (index: number) => {
    setAgenda(agenda.filter((_, i) => i !== index));
  };

  const createMeetingMutation = useMutation({
    mutationFn: (data: MeetingCreatePayload) => mutations.createMeeting(data),
    onSuccess: (response: Meeting) => {
      toast.success("Meeting structured successfully!");
      router.push(`/meetings/${response.id}`);
    },
    onError: (error) => {
      console.error("Failed to create meeting", error);
      toast.error("Failed to create meeting. Check console.");
    }
  });

  const handleContinue = () => {
    const nextWeek = new Date();
    nextWeek.setDate(nextWeek.getDate() + 7);

    createMeetingMutation.mutate({
      title: title,
      description: `Meeting focused on: ${agenda.map(a => a.title).join(", ")}`,
      scheduled_at: nextWeek.toISOString(),
      duration_minutes: agenda.reduce((sum, item) => sum + item.duration_mins, 0),
      platform: platform,
      participant_emails: participants.map(p => p.email),
      agenda_items: agenda.map(a => ({ ...a, type: "discussion" }))
    });
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
    >
      {/* Header */}
      <div className="flex items-center gap-4 mb-8">
        <Link href="/meetings" className="p-2 rounded-lg hover:bg-white/[0.04] transition-colors">
          <ArrowLeft className="w-5 h-5 text-on-surface-muted" />
        </Link>
        <h1 className="text-headline-lg text-white">Create New Meeting</h1>
      </div>

      {/* Step Indicator */}
      <div className="flex items-center gap-2 mb-10">
        {steps.map((step, i) => (
          <div key={i} className="flex items-center gap-2 flex-1">
            <div className={`flex items-center gap-2 px-4 py-2 rounded-full text-sm font-medium transition-all ${
              step.completed ? "bg-success/15 text-success" :
              step.active ? "bg-primary/20 text-primary-light border border-primary/30" :
              "bg-white/[0.04] text-on-surface-muted"
            }`}>
              {step.completed ? (
                <Check className="w-4 h-4" />
              ) : (
                <span className="w-5 h-5 rounded-full bg-white/[0.06] flex items-center justify-center text-xs">{i + 1}</span>
              )}
              {step.label}
            </div>
            {i < steps.length - 1 && (
              <div className={`flex-1 h-px ${step.completed ? "bg-success/30" : "bg-white/[0.06]"}`} />
            )}
          </div>
        ))}
      </div>

      <div className="grid grid-cols-5 gap-6">
        {/* Main — Participants */}
        <div className="col-span-3 space-y-6">
          {/* Meeting Summary */}
          <div className="glass-card p-5">
            <h3 className="text-sm font-semibold text-white mb-3">Meeting Summary</h3>
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div className="flex items-center gap-2">
                <Calendar className="w-4 h-4 text-on-surface-muted" />
                <span className="text-on-surface-variant">Next Week</span>
              </div>
              <div className="flex items-center gap-2">
                <Video className="w-4 h-4 text-on-surface-muted" />
                <select 
                  value={platform} 
                  onChange={(e) => setPlatform(e.target.value)}
                  className="bg-transparent text-white focus:outline-none capitalize cursor-pointer hover:text-primary-light transition-colors"
                >
                  <option value="zoom" className="bg-surface">Zoom</option>
                  <option value="teams" className="bg-surface">Teams</option>
                  <option value="meet" className="bg-surface">Meet</option>
                  <option value="other" className="bg-surface">Other</option>
                </select>
              </div>
              <div className="col-span-2">
                <span className="text-on-surface-muted">Title:</span> 
                <input 
                  type="text" 
                  value={title} 
                  onChange={(e) => setTitle(e.target.value)}
                  className="bg-transparent border-b border-white/[0.2] ml-2 text-white font-medium focus:outline-none focus:border-primary-light w-2/3"
                />
              </div>
              <div className="col-span-2"><span className="text-on-surface-muted">Facilitator:</span> <span className="text-white">Admin</span></div>
            </div>
          </div>

          {/* Add Participants */}
          <div>
            <h3 className="text-sm font-semibold text-white mb-3">Add Participants</h3>
            <div className="flex gap-3 mb-4">
              <input
                type="email"
                placeholder="email@company.com"
                value={newEmail}
                onChange={(e) => setNewEmail(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && addParticipant()}
                className="input-field flex-1"
              />
              <button onClick={addParticipant} className="btn-primary flex items-center gap-2">
                <Plus className="w-4 h-4" /> Add
              </button>
            </div>

            {/* Participant List */}
            <div className="glass-card overflow-hidden">
              {participants.map((p, i) => (
                <div key={i} className="flex items-center justify-between px-5 py-3 border-b border-white/[0.04] last:border-0 hover:bg-white/[0.02] transition-colors">
                  <div className="flex items-center gap-3">
                    <div className="w-8 h-8 rounded-full bg-primary/15 flex items-center justify-center text-primary-light text-xs font-bold">
                      {p.email.substring(0, 2).toUpperCase()}
                    </div>
                    <span className="text-sm text-white">{p.email}</span>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className={`badge text-xs ${p.role === "Decision Maker" ? "badge-amber" : "bg-white/[0.04] text-on-surface-muted"}`}>
                      {p.role}
                    </span>
                  </div>
                </div>
              ))}
              <div className="px-5 py-3 text-xs text-on-surface-muted">
                Total: {participants.length} participants added
              </div>
            </div>
          </div>
        </div>

        {/* Right Panel */}
        <div className="col-span-2 space-y-6">
          {/* Agenda */}
          <div className="glass-card p-5">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-semibold text-white">Meeting Agenda</h3>
              <span className="text-xs text-on-surface-muted">
                {agenda.reduce((sum, item) => sum + item.duration_mins, 0)} min total
              </span>
            </div>
            
            <div className="space-y-2 mb-4">
              {agenda.map((a, i) => (
                <div key={i} className="flex items-center justify-between py-2 px-3 bg-white/[0.02] rounded-lg text-sm group">
                  <div className="flex items-center gap-2">
                    <span className="text-[10px] font-bold text-on-surface-muted">{i + 1}</span>
                    <span className="text-on-surface-variant">{a.title}</span>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-xs text-on-surface-muted">{a.duration_mins} min</span>
                    <button 
                      onClick={() => removeAgendaItem(i)}
                      className="text-on-surface-muted hover:text-danger opacity-0 group-hover:opacity-100 transition-all"
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              ))}
            </div>

            <div className="flex gap-2">
              <input 
                type="text" 
                placeholder="New topic..." 
                value={newAgendaTitle}
                onChange={e => setNewAgendaTitle(e.target.value)}
                onKeyDown={e => e.key === "Enter" && addAgendaItem()}
                className="bg-black/20 border border-white/10 rounded px-3 py-1.5 text-xs text-white flex-1 focus:outline-none focus:border-primary-light"
              />
              <select 
                value={newAgendaMins}
                onChange={e => setNewAgendaMins(parseInt(e.target.value))}
                className="bg-black/20 border border-white/10 rounded px-2 py-1.5 text-xs text-white focus:outline-none"
              >
                {[5, 10, 15, 30, 45, 60].map(m => (
                  <option key={m} value={m} className="bg-surface">{m}m</option>
                ))}
              </select>
              <button 
                onClick={addAgendaItem}
                className="p-1.5 rounded bg-primary/20 text-primary-light hover:bg-primary/30 transition-colors"
              >
                <Plus className="w-4 h-4" />
              </button>
            </div>
          </div>

          {/* AI Preview */}
          <div className="glass-card p-5 border border-primary/20">
            <div className="flex items-center gap-2 mb-3">
              <Sparkles className="w-5 h-5 text-primary-light" />
              <h3 className="text-sm font-semibold text-white">AI Survey Preview</h3>
            </div>
            <p className="text-xs text-on-surface-variant leading-relaxed mb-4">
              In the next step, Quorum&apos;s AI will generate targeted survey questions based on your agenda and participants.
              Questions will be tailored to surface hidden tensions and elicit honest, anonymous feedback.
            </p>
            <div className="flex items-center gap-2 text-xs text-primary-light">
              <div className="w-2 h-2 rounded-full bg-primary animate-pulse" />
              <span>AI ready to generate 5-7 targeted questions</span>
            </div>
          </div>
        </div>
      </div>

      {/* Footer Navigation */}
      <div className="flex items-center justify-between mt-10 pt-6 border-t border-white/[0.06]">
        <Link href="/meetings" className="btn-ghost flex items-center gap-2">
          <ArrowLeft className="w-4 h-4" /> Back
        </Link>
        <button 
          className="btn-primary flex items-center gap-2"
          onClick={handleContinue}
          disabled={createMeetingMutation.isPending}
        >
          {createMeetingMutation.isPending ? "Creating..." : "Continue to AI Survey"} 
          <ArrowRight className="w-4 h-4" />
        </button>
      </div>
    </motion.div>
  );
}
