"use client";

import { motion } from "framer-motion";
import { Lock, Shield, Sparkles, ChevronLeft, ChevronRight, Clock } from "lucide-react";
import { useState } from "react";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import { queries, mutations, SurveyQuestion, SurveySubmitPayload } from "@/lib/api";

type LocalSurveyQuestion = SurveyQuestion & { id: string };

const fallbackQuestions: LocalSurveyQuestion[] = [
  { id: "q1", text: "How confident are you in the current timeline?", type: "scale_1_10", include_confidence_rating: true },
  { id: "q2", text: "What is the biggest risk we aren't talking about?", type: "open_text" },
  { id: "q3", text: "Should we proceed with the Q3 expansion?", type: "multiple_choice", options: ["Yes", "No", "Needs modification"], include_confidence_rating: true },
];

export default function SurveyPage() {
  const { id } = useParams() as { id: string };
  const router = useRouter();
  const searchParams = useSearchParams();
  const token = searchParams.get("token") || "demo-token";

  const { data: meeting, isLoading } = useQuery({
    queryKey: ["meeting", id],
    queryFn: () => queries.getMeeting(id),
  });

  const [currentQ, setCurrentQ] = useState(0);
  const [answers, setAnswers] = useState<Record<string, string | number | string[]>>({});

  const submitMutation = useMutation({
    mutationFn: (data: SurveySubmitPayload) => mutations.submitSurvey(id, data),
    onSuccess: () => {
      import("sonner").then(({ toast }) => {
        toast.success("Survey submitted successfully! Thank you for your honest feedback.");
      });
      router.push("/");
    },
    onError: () => {
      import("sonner").then(({ toast }) => {
        toast.error("Failed to submit survey. Please try again.");
      });
    }
  });

  if (isLoading) {
    return <div className="min-h-screen bg-surface-dim flex items-center justify-center text-on-surface-muted">Loading survey...</div>;
  }

  const currentQuestions: LocalSurveyQuestion[] =
    (meeting?.generated_questions as LocalSurveyQuestion[] | undefined) || fallbackQuestions;

  const handleSubmit = () => {
    const formattedResponses = currentQuestions.map((q, i) => ({
      question_id: q.id || `q_${i + 1}`,
      answer: answers[i] || (q.type === "scale_1_10" ? 5 : ""),
      confidence: q.include_confidence_rating ? (answers[`${i}_conf`] as number || 5) / 10 : undefined
    }));

    submitMutation.mutate({
      token: token,
      responses: formattedResponses
    });
  };

  const q = currentQuestions[currentQ];
  const progress = ((currentQ + 1) / currentQuestions.length) * 100;

  return (
    <div className="min-h-screen bg-surface-dim flex flex-col items-center justify-center p-6">
      {/* Trust Banner */}
      <motion.div 
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-xl mb-8 flex items-center justify-center gap-2 px-4 py-2 bg-success/10 border border-success/20 rounded-full"
      >
        <Shield className="w-4 h-4 text-success" />
        <span className="text-xs font-medium text-success">End-to-End Encrypted & Fully Anonymous</span>
      </motion.div>

      <main className="w-full max-w-xl">
        <motion.div 
          key={currentQ}
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -20 }}
          className="glass-card p-8 md:p-10 relative overflow-hidden"
        >
          {/* Progress Bar */}
          <div className="absolute top-0 left-0 right-0 h-1 bg-white/[0.04]">
            <motion.div 
              className="h-full bg-primary shadow-glow-sm" 
              initial={{ width: 0 }}
              animate={{ width: `${progress}%` }}
            />
          </div>

          <div className="flex items-center justify-between mb-8">
            <span className="text-[10px] font-bold text-on-surface-muted uppercase tracking-widest">Question {currentQ + 1} of {currentQuestions.length}</span>
            <div className="flex items-center gap-1 text-[10px] text-on-surface-muted">
              <Clock className="w-3 h-3" />
              <span>Est. 2 mins left</span>
            </div>
          </div>

          <h2 className="text-xl font-semibold text-white mb-8 leading-tight">{q.text}</h2>

          <div className="min-h-[240px]">
            {q.type === "scale_1_10" && (
              <div className="space-y-12 py-4">
                <input 
                  type="range" min="1" max="10" 
                  value={(answers[currentQ] as number) || 5}
                  onChange={(e) => setAnswers({ ...answers, [currentQ]: parseInt(e.target.value) })}
                  className="w-full accent-primary"
                />
                <div className="flex justify-between text-xs font-medium">
                  <span className="text-on-surface-muted">Not at all</span>
                  <span className="text-2xl font-bold text-primary">{(answers[currentQ] as number) || 5}</span>
                  <span className="text-on-surface-muted">Extremely</span>
                </div>
              </div>
            )}

            {q.type === "open_text" && (
              <textarea 
                className="input-field min-h-[160px] py-4 resize-none"
                placeholder="Share your honest perspective..."
                value={(answers[currentQ] as string) || ""}
                onChange={(e) => setAnswers({ ...answers, [currentQ]: e.target.value })}
              />
            )}

            {q.type === "multiple_choice" && (
              <div className="space-y-6">
                <div className="space-y-3">
                  {q.options?.map((opt: string, i: number) => (
                    <label key={i} className={`flex items-center gap-3 p-4 rounded-lg border cursor-pointer transition-all ${
                      answers[currentQ] === opt
                        ? "border-primary/40 bg-primary/10"
                        : "border-white/[0.06] hover:border-white/[0.12] hover:bg-white/[0.02]"
                    }`}>
                      <div className={`w-5 h-5 rounded-full border-2 flex items-center justify-center ${
                        answers[currentQ] === opt ? "border-primary bg-primary" : "border-white/20"
                      }`}>
                        {answers[currentQ] === opt && <div className="w-2 h-2 rounded-full bg-white" />}
                      </div>
                      <span className="text-sm text-on-surface-variant">{opt}</span>
                      <input
                        type="radio"
                        name={`q${currentQ}`}
                        className="hidden"
                        onChange={() => setAnswers({ ...answers, [currentQ]: opt })}
                      />
                    </label>
                  ))}
                </div>

                {q.include_confidence_rating && answers[currentQ] && (
                  <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="pt-4 border-t border-white/[0.06]">
                    <p className="text-sm font-medium text-white mb-4">How confident are you in this view?</p>
                    <input
                      type="range"
                      min="1"
                      max="10"
                      value={(answers[`${currentQ}_conf`] as number) || 5}
                      onChange={(e) => setAnswers({ ...answers, [`${currentQ}_conf`]: parseInt(e.target.value) })}
                      className="w-full accent-secondary"
                    />
                    <div className="flex justify-between text-[10px] text-on-surface-muted mt-2">
                      <span>Pure Guess</span>
                      <span className="text-lg font-bold text-secondary">{(answers[`${currentQ}_conf`] as number) || 5}</span>
                      <span>Absolutely Certain</span>
                    </div>
                  </motion.div>
                )}
              </div>
            )}
          </div>

          {/* Navigation */}
          <div className="mt-10 flex items-center justify-between border-t border-white/[0.06] pt-8">
            <button
              onClick={() => setCurrentQ(Math.max(0, currentQ - 1))}
              disabled={currentQ === 0}
              className="btn-ghost flex items-center gap-2 disabled:opacity-30"
            >
              <ChevronLeft className="w-4 h-4" /> Back
            </button>

            <div className="flex gap-1.5">
              {currentQuestions.map((_, i) => (
                <div 
                  key={i} 
                  className={`w-1.5 h-1.5 rounded-full transition-all ${
                    i === currentQ ? "bg-primary w-4" : i < currentQ ? "bg-primary/40" : "bg-white/10"
                  }`}
                />
              ))}
            </div>

            {currentQ < currentQuestions.length - 1 ? (
              <button
                onClick={() => setCurrentQ(currentQ + 1)}
                className="btn-ghost flex items-center gap-2"
              >
                Next <ChevronRight className="w-4 h-4" />
              </button>
            ) : (
              <button 
                onClick={handleSubmit}
                disabled={submitMutation.isPending}
                className="btn-primary flex items-center gap-2"
              >
                {submitMutation.isPending ? "Submitting..." : <><Lock className="w-4 h-4" /> Submit Anonymously</>}
              </button>
            )}
          </div>

          {/* Footer Note */}
          <p className="text-center text-xs text-on-surface-muted mt-8 flex items-center justify-center gap-1.5">
            <Shield className="w-3 h-3" />
            Protected by one-way cryptographic hashing. Your responses cannot be traced back to you.
          </p>
        </motion.div>
      </main>
    </div>
  );
}
