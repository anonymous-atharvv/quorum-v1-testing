"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import {
  Sparkles, Brain, Zap, BarChart3, Shield, Lock, Eye,
  Check, ArrowRight, Star
} from "lucide-react";

const fadeUp = {
  hidden: { opacity: 0, y: 30 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.6, ease: "easeOut" } },
};

const stagger = {
  visible: { transition: { staggerChildren: 0.15 } },
};

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-surface-dim text-on-surface overflow-hidden">
      {/* Gradient Mesh Background */}
      <div className="fixed inset-0 pointer-events-none">
        <div className="absolute top-0 left-1/4 w-[600px] h-[600px] bg-primary/10 rounded-full blur-[128px]" />
        <div className="absolute bottom-1/4 right-1/4 w-[500px] h-[500px] bg-secondary/8 rounded-full blur-[128px]" />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[800px] bg-primary/5 rounded-full blur-[160px]" />
      </div>

      {/* Navigation */}
      <nav className="relative z-50 border-b border-white/[0.06] bg-surface-dim/80 backdrop-blur-xl">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-gradient-primary flex items-center justify-center shadow-glow">
              <Sparkles className="w-4 h-4 text-white" />
            </div>
            <span className="text-xl font-bold text-white tracking-tight">Quorum</span>
          </Link>
          <div className="hidden md:flex items-center gap-8">
            <a href="#how-it-works" className="text-sm text-on-surface-variant hover:text-white transition-colors">How It Works</a>
            <a href="#pricing" className="text-sm text-on-surface-variant hover:text-white transition-colors">Pricing</a>
            <a href="#security" className="text-sm text-on-surface-variant hover:text-white transition-colors">Security</a>
          </div>
          <div className="flex items-center gap-3">
            <Link href="/login" className="btn-ghost text-sm py-2 px-4">Sign In</Link>
            <Link href="/login" className="btn-primary text-sm py-2 px-5">Start Free Trial</Link>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="relative z-10 pt-24 pb-32">
        <motion.div
          className="max-w-7xl mx-auto px-6 text-center"
          initial="hidden"
          animate="visible"
          variants={stagger}
        >
          <motion.div variants={fadeUp} className="mb-6">
            <span className="badge-violet text-xs uppercase tracking-widest px-4 py-1.5 rounded-full border border-primary/20 shadow-glow-sm">
              <Sparkles className="w-3 h-3" /> AI-Powered Decision Intelligence
            </span>
          </motion.div>

          <motion.h1 variants={fadeUp} className="text-display-lg max-w-4xl mx-auto mb-6 text-balance leading-[1.1]">
            Make Every Group Decision{" "}
            <span className="text-gradient font-black tracking-tighter">Measurably Better</span>
          </motion.h1>

          <motion.p variants={fadeUp} className="text-body-lg text-on-surface-variant max-w-2xl mx-auto mb-10 text-balance">
            Quorum uses AI to surface hidden tensions before your meeting, detect groupthink in real-time, 
            and track decision outcomes over time. The first platform designed to improve decision quality — 
            not just meeting efficiency.
          </motion.p>

          <motion.div variants={fadeUp} className="flex flex-col sm:flex-row items-center justify-center gap-4 mb-20">
            <Link href="/login" className="btn-primary text-base py-4 px-10 flex items-center gap-2 group">
              Start Free Trial <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
            </Link>
            <Link href="/contact" className="btn-ghost text-base py-4 px-10 border border-white/10 hover:bg-white/[0.04]">
              Book a Demo
            </Link>
          </motion.div>

          {/* Floating Feature Cards */}
          <div className="relative min-h-[420px] mt-12 hidden lg:block">
            {/* Tension Map Preview */}
            <div className="absolute left-0 top-1/2 -translate-y-1/2">
              <motion.div 
                className="glass-card p-4 w-[280px] shadow-glow-lg text-left"
                animate={{ y: [0, -15, 0] }}
                transition={{ duration: 5, repeat: Infinity, ease: "easeInOut" }}
              >
                <div className="flex items-center gap-2 mb-3">
                  <Brain className="w-4 h-4 text-primary-light" />
                  <span className="text-xs font-bold text-white uppercase tracking-wider">Tension Map</span>
                </div>
                <div className="space-y-2">
                  <div className="h-1.5 w-full bg-white/[0.06] rounded-full overflow-hidden">
                    <div className="h-full w-[85%] bg-secondary rounded-full" />
                  </div>
                  <div className="h-1.5 w-[60%] bg-white/[0.06] rounded-full overflow-hidden">
                    <div className="h-full w-full bg-primary rounded-full" />
                  </div>
                  <p className="text-[10px] text-on-surface-muted mt-2">
                    3 hidden tensions identified in &ldquo;Q3 Roadmap&rdquo;
                  </p>
                </div>
              </motion.div>
            </div>

            {/* HiPPO Alert Preview */}
            <div className="absolute right-0 top-1/2 -translate-y-1/2">
              <motion.div 
                className="glass-card p-4 w-[280px] border-accent/30 shadow-glow-amber text-left"
                animate={{ y: [0, 15, 0] }}
                transition={{ duration: 6, repeat: Infinity, ease: "easeInOut", delay: 1 }}
              >
                <div className="flex items-center gap-2 mb-2">
                  <Zap className="w-4 h-4 text-accent" />
                  <span className="text-xs font-bold text-white uppercase">Live Alert</span>
                </div>
                <p className="text-[11px] text-on-surface-variant leading-relaxed">
                  &ldquo;Alex J. has dominated 42% of speaking time. Sarah C. has not spoken yet.&rdquo;
                </p>
                <div className="mt-2 text-[10px] text-accent font-medium">Intervention: Call on Sarah</div>
              </motion.div>
            </div>

            {/* Central Visual */}
            <div className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[400px] bg-gradient-to-b from-primary/10 to-transparent rounded-[40px] blur-3xl" />
            <div className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-10 w-full max-w-lg xl:max-w-3xl">
              <div className="rounded-2xl border border-white/[0.08] bg-surface/40 backdrop-blur-2xl overflow-hidden shadow-2xl">
                <div className="h-10 border-b border-white/[0.08] flex items-center justify-between px-4 bg-white/[0.02]">
                  <div className="flex gap-1.5">
                    <div className="w-2.5 h-2.5 rounded-full bg-danger/40" />
                    <div className="w-2.5 h-2.5 rounded-full bg-accent/40" />
                    <div className="w-2.5 h-2.5 rounded-full bg-success/40" />
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="w-2 h-2 rounded-full bg-success animate-pulse" />
                    <span className="text-[10px] font-mono text-on-surface-muted uppercase tracking-widest">Live Session: active</span>
                  </div>
                </div>
                <div className="p-8">
                  <div className="grid grid-cols-12 gap-8">
                    {/* Left Panel: Real-time Transcript */}
                    <div className="col-span-7 space-y-4">
                      <div className="flex gap-3">
                        <div className="w-6 h-6 rounded bg-primary/20 flex-shrink-0 flex items-center justify-center text-[8px] text-primary-light font-bold">AJ</div>
                        <div className="space-y-1 flex-1">
                          <p className="text-[10px] text-on-surface-muted font-medium">Alex J. • 12:45</p>
                          <p className="text-xs text-white leading-relaxed">
                            I think we should double down on the Q3 expansion. The data suggests...
                          </p>
                        </div>
                      </div>
                      <div className="flex gap-3">
                        <div className="w-6 h-6 rounded bg-secondary/20 flex-shrink-0 flex items-center justify-center text-[8px] text-secondary font-bold">SC</div>
                        <div className="space-y-1 flex-1">
                          <p className="text-[10px] text-on-surface-muted font-medium">Sarah C. • 12:46</p>
                          <p className="text-xs text-white leading-relaxed">
                            Wait, are we considering the resource constraints in Q4?
                          </p>
                        </div>
                      </div>
                      <div className="flex gap-3 opacity-40">
                        <div className="w-6 h-6 rounded bg-white/[0.06] flex-shrink-0 flex items-center justify-center text-[8px] text-on-surface-muted font-bold">MP</div>
                        <div className="space-y-1 flex-1">
                          <p className="text-[10px] text-on-surface-muted font-medium">Michael P. • 12:47</p>
                          <p className="text-xs text-white/50 leading-relaxed">
                            I agree with Alex, but we need a backup plan...
                          </p>
                        </div>
                      </div>
                    </div>
                    {/* Right Panel: Intelligence Cards */}
                    <div className="col-span-5 space-y-4">
                      <div className="glass-card p-4 border-primary/20 bg-primary/5">
                        <div className="flex items-center gap-2 mb-2">
                          <Brain className="w-3.5 h-3.5 text-primary-light" />
                          <span className="text-[10px] font-bold text-white uppercase">Tension Detected</span>
                        </div>
                        <div className="h-2 w-full bg-white/[0.1] rounded-full overflow-hidden">
                          <div className="h-full w-3/4 bg-primary-light" />
                        </div>
                        <p className="text-[10px] text-on-surface-variant mt-2 leading-tight">
                          Conflicting views on &ldquo;Timeline Risk&rdquo; identified.
                        </p>
                      </div>
                      <div className="glass-card p-4 border-accent/20 bg-accent/5">
                        <div className="flex items-center gap-2 mb-2">
                          <Zap className="w-3.5 h-3.5 text-accent" />
                          <span className="text-[10px] font-bold text-white uppercase">Intervention</span>
                        </div>
                        <p className="text-[10px] text-on-surface-variant leading-tight">
                          Ask Sarah about the Q4 resource constraints.
                        </p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <motion.div variants={fadeUp} className="flex items-center justify-center gap-6 text-sm text-on-surface-muted mt-20">
            <span className="flex items-center gap-1.5"><Shield className="w-4 h-4 text-success" /> SOC 2 Type II Ready</span>
            <span className="w-1 h-1 rounded-full bg-outline-variant" />
            <span className="flex items-center gap-1.5"><Lock className="w-4 h-4 text-secondary" /> GDPR Compliant</span>
            <span className="w-1 h-1 rounded-full bg-outline-variant" />
            <span className="flex items-center gap-1.5"><Eye className="w-4 h-4 text-primary-light" /> Anonymous by Design</span>
          </motion.div>
        </motion.div>
      </section>

      {/* Stats Bar */}
      <section className="relative z-10 py-8 border-y border-white/[0.06] bg-surface/50 backdrop-blur-sm">
        <div className="max-w-7xl mx-auto px-6 grid grid-cols-4 gap-8 text-center">
          {[
            { value: "$37B", label: "Lost annually to bad decisions" },
            { value: "34%", label: "Improvement in decision accuracy" },
            { value: "73%", label: "Average survey response rate" },
            { value: "< 45s", label: "Tension map generation time" },
          ].map((stat, i) => (
            <div key={i}>
              <p className="text-2xl font-bold text-gradient">{stat.value}</p>
              <p className="text-sm text-on-surface-muted mt-1">{stat.label}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="relative z-10 py-24">
        <div className="max-w-7xl mx-auto px-6">
          <motion.div
            className="text-center mb-16"
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, margin: "-100px" }}
            variants={stagger}
          >
            <motion.p variants={fadeUp} className="text-label-md text-secondary uppercase tracking-widest mb-3">
              Three Phases of Intelligence
            </motion.p>
            <motion.h2 variants={fadeUp} className="text-display-sm text-white">
              How Quorum Works
            </motion.h2>
          </motion.div>

          <motion.div
            className="grid md:grid-cols-3 gap-6"
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, margin: "-100px" }}
            variants={stagger}
          >
            {[
              {
                icon: Brain,
                phase: "Before",
                title: "AI-Powered Anonymous Surveys",
                description: "Quorum generates targeted questions, collects anonymous responses, and builds a tension map revealing what people actually think — but won't say in the room.",
                color: "text-primary-light",
                border: "border-primary/20",
                glow: "shadow-glow",
              },
              {
                icon: Zap,
                phase: "During",
                title: "Live Meeting Intelligence",
                description: "Real-time detection of HiPPO dynamics, groupthink signals, and missing perspectives. Precise interventions delivered to the facilitator at the right moment.",
                color: "text-secondary",
                border: "border-secondary/20",
                glow: "shadow-glow-cyan",
              },
              {
                icon: BarChart3,
                phase: "After",
                title: "Decision Outcome Tracking",
                description: "Capture decisions structurally, schedule 30/90/180-day check-ins, and build a Group Intelligence Profile showing your team's blind spots and overconfidence patterns.",
                color: "text-accent-light",
                border: "border-accent/20",
                glow: "shadow-glow-amber",
              },
            ].map((item, i) => (
              <motion.div
                key={i}
                variants={fadeUp}
                className={`glass-card-hover p-8 ${item.border}`}
              >
                <div className={`w-12 h-12 rounded-xl bg-white/[0.06] flex items-center justify-center mb-5 ${item.color}`}>
                  <item.icon className="w-6 h-6" />
                </div>
                <p className={`text-label-sm uppercase tracking-widest mb-2 ${item.color}`}>{item.phase}</p>
                <h3 className="text-headline-sm text-white mb-3">{item.title}</h3>
                <p className="text-body-sm text-on-surface-variant leading-relaxed">{item.description}</p>
              </motion.div>
            ))}
          </motion.div>
        </div>
      </section>

      {/* Social Proof */}
      <section className="relative z-10 py-24 bg-surface/50 border-y border-white/[0.06]">
        <div className="max-w-7xl mx-auto px-6">
          <div className="glass-card p-10 text-center">
            <p className="text-body-lg text-on-surface-variant italic max-w-2xl mx-auto mb-6">
              &ldquo;Quorum showed us tensions our team never would have surfaced. 
              It changed how we make decisions. Our decision accuracy improved by 34% in the first quarter.&rdquo;
            </p>
            <div className="flex items-center justify-center gap-2">
              <div className="w-10 h-10 rounded-full bg-gradient-primary flex items-center justify-center text-white font-bold text-sm">VP</div>
              <div className="text-left">
                <p className="text-sm font-medium text-white">VP of Product</p>
                <p className="text-xs text-on-surface-muted">Series B SaaS • 200 employees</p>
              </div>
            </div>
            <div className="flex items-center justify-center gap-1 mt-4">
              {[...Array(5)].map((_, i) => (
                <Star key={i} className="w-4 h-4 text-accent fill-accent" />
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Pricing */}
      <section id="pricing" className="relative z-10 py-24">
        <div className="max-w-7xl mx-auto px-6">
          <div className="text-center mb-16">
            <p className="text-label-md text-secondary uppercase tracking-widest mb-3">Simple Pricing</p>
            <h2 className="text-display-sm text-white mb-4">Invest in Better Decisions</h2>
            <p className="text-body-md text-on-surface-variant max-w-xl mx-auto">
              Every plan includes anonymous surveys, tension maps, and facilitator briefs.
            </p>
          </div>

          <div className="grid md:grid-cols-3 gap-6 max-w-5xl mx-auto">
            {/* Starter */}
            <div className="glass-card p-8 flex flex-col">
              <p className="text-label-md text-on-surface-muted uppercase tracking-widest mb-2">Starter</p>
              <div className="flex items-baseline gap-1 mb-1">
                <span className="text-4xl font-bold text-white">$49</span>
                <span className="text-on-surface-muted">/seat/mo</span>
              </div>
              <p className="text-sm text-on-surface-variant mb-6">For teams testing decision intelligence</p>
              <ul className="space-y-3 flex-1 mb-8">
                {["Up to 10 seats", "5 meetings/month", "AI survey engine", "Tension maps", "Email support"].map((f) => (
                  <li key={f} className="flex items-center gap-2 text-sm text-on-surface-variant">
                    <Check className="w-4 h-4 text-success shrink-0" /> {f}
                  </li>
                ))}
              </ul>
              <button className="btn-ghost w-full">Get Started</button>
            </div>

            {/* Growth — Featured */}
            <div className="glass-card p-8 flex flex-col border-primary/30 relative overflow-hidden">
              <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-primary" />
              <div className="flex items-center justify-between mb-2">
                <p className="text-label-md text-primary-light uppercase tracking-widest">Growth</p>
                <span className="badge-violet text-xs">Most Popular</span>
              </div>
              <div className="flex items-baseline gap-1 mb-1">
                <span className="text-4xl font-bold text-white">$99</span>
                <span className="text-on-surface-muted">/seat/mo</span>
              </div>
              <p className="text-sm text-on-surface-variant mb-6">For orgs serious about better decisions</p>
              <ul className="space-y-3 flex-1 mb-8">
                {[
                  "Unlimited seats",
                  "Unlimited meetings",
                  "Live meeting intelligence",
                  "Decision library",
                  "Outcome tracking",
                  "Group Intelligence Profile",
                  "Priority support",
                ].map((f) => (
                  <li key={f} className="flex items-center gap-2 text-sm text-on-surface-variant">
                    <Check className="w-4 h-4 text-success shrink-0" /> {f}
                  </li>
                ))}
              </ul>
              <button className="btn-primary w-full">Start Free Trial</button>
            </div>

            {/* Enterprise */}
            <div className="glass-card p-8 flex flex-col">
              <p className="text-label-md text-on-surface-muted uppercase tracking-widest mb-2">Enterprise</p>
              <div className="flex items-baseline gap-1 mb-1">
                <span className="text-4xl font-bold text-white">Custom</span>
              </div>
              <p className="text-sm text-on-surface-variant mb-6">For organizations at scale</p>
              <ul className="space-y-3 flex-1 mb-8">
                {[
                  "Everything in Growth",
                  "SAML / SSO",
                  "Dedicated success manager",
                  "Custom integrations",
                  "SOC 2 audit package",
                  "On-premise option",
                  "SLA guarantee",
                ].map((f) => (
                  <li key={f} className="flex items-center gap-2 text-sm text-on-surface-variant">
                    <Check className="w-4 h-4 text-success shrink-0" /> {f}
                  </li>
                ))}
              </ul>
              <button className="btn-ghost w-full">Contact Sales</button>
            </div>
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="relative z-10 py-24">
        <div className="max-w-3xl mx-auto px-6 text-center">
          <h2 className="text-display-sm text-white mb-4">Ready to Make Better Decisions?</h2>
          <p className="text-body-lg text-on-surface-variant mb-8">
            Join organizations that are already improving their decision quality with Quorum.
          </p>
          <Link href="/login" className="btn-primary text-lg py-4 px-10 inline-flex items-center gap-2">
            Start Your Free Trial <ArrowRight className="w-5 h-5" />
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="relative z-10 border-t border-white/[0.06] py-12 bg-surface/50">
        <div className="max-w-7xl mx-auto px-6">
          <div className="grid md:grid-cols-4 gap-8 mb-8">
            <div>
              <div className="flex items-center gap-2 mb-4">
                <div className="w-7 h-7 rounded-md bg-gradient-primary flex items-center justify-center">
                  <Sparkles className="w-3.5 h-3.5 text-white" />
                </div>
                <span className="font-bold text-white">Quorum</span>
              </div>
              <p className="text-sm text-on-surface-muted">Built with privacy at its core. Anonymous by design.</p>
            </div>
            {[
              { title: "Product", links: ["Features", "Pricing", "Security", "Integrations"] },
              { title: "Company", links: ["About", "Blog", "Careers", "Contact"] },
              { title: "Legal", links: ["Privacy Policy", "Terms of Service", "GDPR", "DPA"] },
            ].map((col) => (
              <div key={col.title}>
                <p className="text-sm font-semibold text-white mb-3">{col.title}</p>
                <ul className="space-y-2">
                  {col.links.map((link) => (
                    <li key={link}>
                      <span className="text-sm text-on-surface-muted cursor-default">{link}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
          <div className="pt-8 border-t border-white/[0.06] text-center text-sm text-on-surface-muted">
            © 2026 Quorum Technologies, Inc. All rights reserved.
          </div>
        </div>
      </footer>
    </div>
  );
}
