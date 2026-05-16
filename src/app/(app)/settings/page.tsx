"use client";

import { motion } from "framer-motion";
import { useQuery } from "@tanstack/react-query";
import {
  Settings as SettingsIcon, Users, CreditCard, Plug, Shield, Database,
  UserPlus, Upload, Crown
} from "lucide-react";
import { useState } from "react";
import { OrgUser, queries } from "@/lib/api";

const fadeUp = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.4 } },
};

const tabs = [
  { label: "General", icon: SettingsIcon },
  { label: "Team Members", icon: Users },
  { label: "Billing", icon: CreditCard },
  { label: "Integrations", icon: Plug },
  { label: "Security", icon: Shield },
  { label: "GDPR & Privacy", icon: Database },
];

export default function SettingsPage() {
  const [activeTab, setActiveTab] = useState("Team Members");

  const { data: orgData } = useQuery({
    queryKey: ["org"],
    queryFn: () => queries.getOrg(),
  });

  const { data: usersData } = useQuery({
    queryKey: ["orgUsers"],
    queryFn: () => queries.getOrgUsers(),
  });

  const org = orgData;
  const teamMembers = usersData?.data || [];

  return (
    <motion.div initial="hidden" animate="visible" variants={{ visible: { transition: { staggerChildren: 0.08 } } }}>
      {/* Header */}
      <motion.div variants={fadeUp} className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-headline-lg text-white flex items-center gap-3">
            <SettingsIcon className="w-7 h-7 text-on-surface-variant" /> Settings
          </h1>
          <div className="flex items-center gap-3 mt-1">
            <span className="text-body-sm text-on-surface-muted">{org?.name || "Acme Corp"}</span>
            <span className="badge-violet text-xs flex items-center gap-1"><Crown className="w-3 h-3" /> Growth — $99/seat/mo</span>
            <span className="text-xs text-on-surface-muted">{org?.seats_used || 0} of {org?.seat_count || 25} seats used</span>
          </div>
        </div>
      </motion.div>

      {/* Tabs */}
      <motion.div variants={fadeUp} className="flex gap-1 mb-8 border-b border-white/[0.06]">
        {tabs.map((tab) => (
          <button
            key={tab.label}
            onClick={() => setActiveTab(tab.label)}
            className={`flex items-center gap-2 px-4 py-3 text-sm font-medium transition-all border-b-2 ${
              activeTab === tab.label
                ? "text-white border-primary"
                : "text-on-surface-muted border-transparent hover:text-white hover:border-white/10"
            }`}
          >
            <tab.icon className="w-4 h-4" />
            {tab.label}
          </button>
        ))}
      </motion.div>

      {/* Team Members Tab Content */}
      <motion.div variants={fadeUp}>
        {/* Invite */}
        <div className="glass-card p-5 mb-6">
          <h3 className="text-sm font-semibold text-white mb-3">Invite Team Member</h3>
          <div className="flex gap-3">
            <input type="email" placeholder="email@company.com" className="input-field flex-1" />
            <select className="input-field w-40">
              <option>Member</option>
              <option>Facilitator</option>
              <option>Admin</option>
            </select>
            <button className="btn-primary flex items-center gap-2">
              <UserPlus className="w-4 h-4" /> Send Invite
            </button>
          </div>
          <button className="text-xs text-secondary hover:underline mt-2 flex items-center gap-1">
            <Upload className="w-3 h-3" /> Bulk Invite via CSV
          </button>
        </div>

        {/* Team Table */}
        <div className="glass-card overflow-hidden mb-8">
          <table className="w-full">
            <thead>
              <tr className="border-b border-white/[0.06]">
                <th className="text-left text-label-sm text-on-surface-muted uppercase tracking-widest px-5 py-3">Name</th>
                <th className="text-left text-label-sm text-on-surface-muted uppercase tracking-widest px-5 py-3">Email</th>
                <th className="text-left text-label-sm text-on-surface-muted uppercase tracking-widest px-5 py-3">Role</th>
                <th className="text-left text-label-sm text-on-surface-muted uppercase tracking-widest px-5 py-3">Status</th>
                <th className="text-left text-label-sm text-on-surface-muted uppercase tracking-widest px-5 py-3">Last Active</th>
                <th className="text-left text-label-sm text-on-surface-muted uppercase tracking-widest px-5 py-3">Actions</th>
              </tr>
            </thead>
            <tbody>
              {teamMembers.map((m: OrgUser, i: number) => {
                const isOwner = m.role.toLowerCase() === "admin" || m.role.toLowerCase() === "owner";
                const roleBadge = isOwner ? "bg-accent/15 text-accent-light" : "bg-white/[0.06] text-on-surface-variant";
                return (
                  <tr key={i} className="table-row">
                    <td className="px-5 py-4">
                      <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-full bg-gradient-primary flex items-center justify-center text-white text-xs font-bold">
                          {m.name ? m.name.split(" ").map((n: string) => n[0]).join("").substring(0,2) : "?"}
                        </div>
                        <span className="text-sm font-medium text-white">{m.name || "Unknown"}</span>
                      </div>
                    </td>
                    <td className="px-5 py-4 text-sm text-on-surface-variant">{m.email}</td>
                    <td className="px-5 py-4">
                      <span className={`badge text-xs ${roleBadge}`}>{m.role}</span>
                    </td>
                    <td className="px-5 py-4">
                      <span className="flex items-center gap-1.5 text-sm">
                        <span className={`w-2 h-2 rounded-full ${m.status === "Active" ? "bg-success" : "bg-accent"}`} />
                        <span className="text-on-surface-variant">{m.status}</span>
                      </span>
                    </td>
                    <td className="px-5 py-4 text-sm text-on-surface-muted">{m.last_active}</td>
                    <td className="px-5 py-4">
                      {!isOwner && (
                        <div className="flex items-center gap-2">
                          <button className="text-xs text-secondary hover:text-secondary-light transition-colors">Edit</button>
                          <button className="text-xs text-on-surface-muted hover:text-danger transition-colors">
                            {m.status === "Pending Invite" ? "Revoke" : "Remove"}
                          </button>
                        </div>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Bottom Cards */}
        <div className="grid grid-cols-2 gap-6">
          <div className="glass-card p-6">
            <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
              <CreditCard className="w-4 h-4 text-secondary" /> Billing Summary
            </h3>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between"><span className="text-on-surface-muted">Plan</span><span className="text-white font-medium">Growth</span></div>
              <div className="flex justify-between"><span className="text-on-surface-muted">Seats</span><span className="text-white">8 × $99 = $792/mo</span></div>
              <div className="flex justify-between"><span className="text-on-surface-muted">Next billing</span><span className="text-white">June 1, 2026</span></div>
              <div className="flex justify-between"><span className="text-on-surface-muted">Payment</span><span className="text-white">Visa ••••4242</span></div>
            </div>
            <div className="flex gap-3 mt-4 pt-4 border-t border-white/[0.04]">
              <button className="btn-ghost text-sm py-2 px-4">Manage Billing</button>
              <button className="btn-primary text-sm py-2 px-4">Upgrade to Enterprise</button>
            </div>
          </div>

          <div className="glass-card p-6">
            <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
              <Shield className="w-4 h-4 text-success" /> Security Quick View
            </h3>
            <div className="space-y-3 text-sm">
              <div className="flex justify-between items-center">
                <span className="text-on-surface-muted">SSO</span>
                <span className="text-on-surface-muted text-xs">Enterprise plan required</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-on-surface-muted">MFA</span>
                <span className="text-success text-xs">6/8 users enabled</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-on-surface-muted">API Keys</span>
                <span className="text-white text-xs">2 active</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-on-surface-muted">Last audit log</span>
                <span className="text-white text-xs">Today, 2:34 PM</span>
              </div>
            </div>
            <button className="btn-ghost text-sm py-2 px-4 mt-4 w-full">View Security Settings</button>
          </div>
        </div>
      </motion.div>
    </motion.div>
  );
}
