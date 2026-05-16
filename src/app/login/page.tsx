"use client";

import { motion } from "framer-motion";
import {
  Sparkles, Lock, Eye, ShieldCheck,
  Mail, KeyRound, ArrowRight, EyeOff, Loader2,
  LogIn,
} from "lucide-react";
import { Suspense, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { mutations } from "@/lib/api";

const getErrorMessage = (err: unknown): string => {
  if (typeof err === "object" && err !== null) {
    const maybeResponse = (err as { response?: { data?: { detail?: string } } }).response;
    if (maybeResponse?.data?.detail) {
      return maybeResponse.data.detail;
    }
    const maybeMessage = (err as { message?: string }).message;
    if (maybeMessage) {
      return maybeMessage;
    }
  }
  return "Authentication failed";
};

function LoginPageContent() {
  const [showPassword, setShowPassword] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const router = useRouter();
  const searchParams = useSearchParams();
  const nextPath = searchParams.get("next") || "/dashboard";

  const handleDevLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const response = await mutations.login({ email, password });
      if (response.access_token) {
        localStorage.setItem("auth_token", response.access_token);
        localStorage.setItem("user", JSON.stringify(response.user));
        
        // Set cookie for middleware bypass
        document.cookie = `auth_token=${response.access_token}; path=/; max-age=604800; samesite=lax`;
        
        router.push(nextPath);
      }
    } catch (err: unknown) {
      setError(getErrorMessage(err) || "Invalid email or password");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex">
      <div className="hidden lg:flex w-1/2 relative bg-surface-dim overflow-hidden items-center justify-center">
        <div className="absolute inset-0">
          <div className="absolute top-1/4 left-1/4 w-[400px] h-[400px] bg-primary/15 rounded-full blur-[100px]" />
          <div className="absolute bottom-1/3 right-1/3 w-[350px] h-[350px] bg-secondary/10 rounded-full blur-[100px]" />
        </div>
        <svg className="absolute inset-0 w-full h-full opacity-20" viewBox="0 0 800 800">
          {[...Array(30)].map((_, i) => (
            <circle key={i} cx={100 + (i * 23) % 600} cy={100 + (i * 37) % 600} r={1.5} fill="#6C5CE7" opacity={0.3 + (i % 4) * 0.2} />
          ))}
          {[...Array(15)].map((_, i) => (
            <line key={`l${i}`} x1={100 + (i * 41) % 600} y1={100 + (i * 53) % 600} x2={200 + (i * 31) % 500} y2={200 + (i * 47) % 500} stroke="#6C5CE7" strokeWidth="0.5" opacity="0.15" />
          ))}
        </svg>
        <div className="relative z-10 text-center px-12">
          <div className="w-16 h-16 rounded-2xl bg-gradient-primary flex items-center justify-center shadow-glow-lg mx-auto mb-6">
            <Sparkles className="w-8 h-8 text-white" />
          </div>
          <h1 className="text-4xl font-bold text-white mb-3">Quorum</h1>
          <p className="text-lg text-on-surface-variant mb-10">Collective Intelligence Platform</p>
          <div className="glass-card p-6 max-w-sm mx-auto mb-8">
            <p className="text-3xl font-bold text-gradient mb-2">34%</p>
            <p className="text-sm text-on-surface-variant">improvement in decision accuracy within 6 months</p>
          </div>
          <div className="flex items-center justify-center gap-6 text-xs text-on-surface-muted">
            <span className="flex items-center gap-1"><ShieldCheck className="w-3.5 h-3.5" /> SOC 2</span>
            <span className="flex items-center gap-1"><Lock className="w-3.5 h-3.5" /> GDPR</span>
            <span className="flex items-center gap-1"><Eye className="w-3.5 h-3.5" /> Enterprise Ready</span>
          </div>
        </div>
      </div>

      <div className="flex-1 flex items-center justify-center p-8 bg-surface">
        <motion.div
          className="w-full max-w-md"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
        >
          <div className="glass-card p-8">
            <h2 className="text-heading-lg text-white mb-1">Welcome to Quorum</h2>
            <p className="text-body-sm text-on-surface-muted mb-8">Sign in to your organization</p>

            <a
              href="/auth/login"
              className="btn-primary w-full flex items-center justify-center gap-3 py-3 mb-6"
            >
              <LogIn className="w-5 h-5" />
              Sign in with Auth0
            </a>

            <div className="relative my-6">
              <div className="absolute inset-0 flex items-center">
                <div className="w-full border-t border-white/[0.06]" />
              </div>
              <div className="relative flex justify-center text-xs">
                <span className="px-4 bg-surface-container text-on-surface-muted">or sign in with email (dev)</span>
              </div>
            </div>

            <form onSubmit={handleDevLogin}>
              <div className="space-y-4 mb-6">
                <div>
                  <label className="text-label-sm text-on-surface-variant mb-1.5 block">Email</label>
                  <div className="relative">
                    <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-on-surface-muted" />
                    <input type="email" placeholder="you@company.com" className="input-field pl-10"
                      value={email} onChange={e => setEmail(e.target.value)} required />
                  </div>
                </div>
                <div>
                  <div className="flex items-center justify-between mb-1.5">
                    <label className="text-label-sm text-on-surface-variant">Password</label>
                    <span className="text-xs text-on-surface-muted cursor-default">Forgot password?</span>
                  </div>
                  <div className="relative">
                    <KeyRound className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-on-surface-muted" />
                    <input type={showPassword ? "text" : "password"} placeholder="••••••••"
                      className="input-field pl-10 pr-10"
                      value={password} onChange={e => setPassword(e.target.value)} required />
                    <button type="button" onClick={() => setShowPassword(!showPassword)}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-on-surface-muted hover:text-white transition-colors">
                      {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  </div>
                </div>
              </div>

              {error && <p className="text-danger text-sm mb-4">{error}</p>}

              <button type="submit" disabled={loading} className="btn-primary w-full flex items-center justify-center gap-2 py-3.5 text-base bg-white/10 hover:bg-white/15">
                {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <>Dev Sign In <ArrowRight className="w-4 h-4" /></>}
              </button>
            </form>
          </div>

          <p className="text-center text-xs text-on-surface-muted mt-4">
            By signing in, you agree to our <span className="text-on-surface-muted cursor-default">Terms of Service</span> and <span className="text-on-surface-muted cursor-default">Privacy Policy</span>
          </p>
        </motion.div>
      </div>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-surface-dim" />}>
      <LoginPageContent />
    </Suspense>
  );
}
