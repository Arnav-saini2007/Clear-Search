"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import Image from "next/image";
import {
  CheckCircle,
  AlertCircle,
  Loader2,
  User,
  Mail,
  Phone,
  Link as LinkIcon,
  MapPin,
  Building,
  Brain,
  Sparkles,
  ExternalLink,
  Search,
} from "lucide-react";
import type { Profile, SearchResponse } from "@/components/SearchHero";

interface ResultsDisplayProps {
  data: SearchResponse | null;
  isLoading?: boolean;
}

const VISIBLE_LINKS = 8;
const PHONE_INFO_FIELD = "Valid number format";

const STATUS_CONFIG = {
  success: { icon: CheckCircle, color: "text-emerald-400", bg: "bg-emerald-500/10", label: "Search Complete" },
  error: { icon: AlertCircle, color: "text-red-400", bg: "bg-red-500/10", label: "Search Failed" },
  pending: { icon: Loader2, color: "text-cyan-400", bg: "bg-cyan-500/10", label: "Searching..." },
};

const CONFIDENCE_COLORS = [
  { min: 90, color: "bg-emerald-500", label: "High" },
  { min: 70, color: "bg-amber-500", label: "Medium" },
  { min: 0, color: "bg-rose-500", label: "Low" },
];

function getConfidenceColor(confidence: number) {
  return CONFIDENCE_COLORS.find((c) => confidence >= c.min) || CONFIDENCE_COLORS[2];
}

export default function ResultsDisplay({ data, isLoading = false }: ResultsDisplayProps) {
  if (!data && !isLoading) return null;

  const status = isLoading ? "pending" : data?.status || "pending";
  const { icon: StatusIcon, color, bg, label } = STATUS_CONFIG[status];
  const profiles = data?.profiles || [];

  return (
    <AnimatePresence mode="wait">
      <motion.section
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -20 }}
        transition={{ duration: 0.4, ease: "easeOut" }}
        className="w-full max-w-7xl mx-auto px-4 pb-16"
        role="region"
        aria-label="Search results"
      >
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1, duration: 0.3 }}
          className="flex items-center justify-between mb-8"
        >
          <div className="flex items-center gap-3">
            <div className={`p-2 rounded-xl ${bg}`}>
              <StatusIcon className={`w-5 h-5 ${color} ${isLoading ? "animate-spin" : ""}`} />
            </div>
            <div>
              <h2 className="text-2xl font-bold text-white">{label}</h2>
              <p className="text-sm text-zinc-500">
                {isLoading
                  ? "Checking public sources… handle searches can take up to a minute."
                  : data?.status === "success"
                  ? `Found ${profiles.length} profile${profiles.length !== 1 ? "s" : ""}`
                  : data?.aiSummary}
              </p>
            </div>
          </div>
          {data?.searchId && (
            <span className="text-xs text-zinc-500 font-mono bg-zinc-900 px-3 py-1 rounded-lg">
              ID: {data.searchId.slice(0, 12)}…
            </span>
          )}
        </motion.div>

        {data?.aiSummary && data.status === "success" && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.15, duration: 0.3 }}
            className="mb-8 p-5 bg-zinc-900/50 border border-zinc-800 rounded-2xl"
          >
            <div className="flex items-start gap-3">
              <div className="p-2 rounded-lg bg-cyan-500/10 flex-shrink-0 mt-0.5">
                <Brain className="w-5 h-5 text-cyan-400" />
              </div>
              <div className="flex-1">
                <h3 className="font-semibold text-white mb-2 flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-cyan-400" />
                  Summary
                </h3>
                <p className="text-zinc-300 text-sm leading-relaxed">{data.aiSummary}</p>
              </div>
            </div>
          </motion.div>
        )}
                {data?.searchLinks && data.searchLinks.length > 0 && !isLoading && (
          <div className="mb-8">
            <p className="text-xs uppercase tracking-wider text-zinc-500 mb-2">
              Sites with no free search API. These open in your own browser
            </p>
            <div className="flex flex-wrap gap-2">
              {data.searchLinks.map((l) => (
                <a
                  key={l.url}
                  href={l.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-zinc-400 bg-zinc-900 border border-zinc-800 rounded-lg hover:border-cyan-500/50 hover:text-cyan-400 transition-colors"
                >
                  {l.label}
                  <ExternalLink className="w-3 h-3" />
                </a>
              ))}
            </div>
          </div>
        )}

        {profiles.length > 0 && !isLoading && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.2, duration: 0.3 }}
            className="bento-grid"
          >
            {profiles.map((profile, index) => (
              <ProfileCard key={profile.id} profile={profile} index={index} />
            ))}
          </motion.div>
        )}

        {profiles.length === 0 && !isLoading && data?.status === "success" && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="text-center py-16 bg-zinc-900/30 border border-zinc-800 rounded-2xl"
          >
            <Search className="w-12 h-12 mx-auto text-zinc-600 mb-4" />
            <h3 className="text-lg font-medium text-zinc-400 mb-2">No profiles found</h3>
            <p className="text-zinc-500 text-sm">
              Try adjusting your search query or adding more context.
            </p>
          </motion.div>
        )}

        {isLoading && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="bento-grid"
          >
            {[0, 1, 2].map((i) => (
              <ProfileSkeleton key={i} />
            ))}
          </motion.div>
        )}
      </motion.section>
    </AnimatePresence>
  );
}

function ProfileCard({ profile, index }: { profile: Profile; index: number }) {
  const [showAllLinks, setShowAllLinks] = useState(false);

  const confidence = profile.confidence || 0;
  const { color, label } = getConfidenceColor(confidence);
  const matchedFields = profile.matchedFields || [];
  const links = profile.links || [];
  const phones = profile.phones || [];
  const visibleLinks = showAllLinks ? links : links.slice(0, VISIBLE_LINKS);

  // A phone search describes the number itself, so a "match %" would be misleading
  const isNumberInfo = matchedFields.includes(PHONE_INFO_FIELD);
  const isLargeCard = index === 0 && Boolean(profile.bio);

  return (
    <motion.article
      initial={{ opacity: 0, y: 20, scale: 0.98 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ delay: 0.05 * index, duration: 0.3, ease: "easeOut" }}
      whileHover={{ y: -4, scale: 1.01 }}
      className={`bento-card ${isLargeCard ? "bento-card-large" : ""} group`}
    >
      <div className="flex items-start gap-4">
        <div className="relative flex-shrink-0">
          {profile.avatar ? (
            <Image
              src={profile.avatar}
              alt=""
              width={64}
              height={64}
              className="w-16 h-16 rounded-xl object-cover ring-2 ring-zinc-800"
            />
          ) : (
            <div className="w-16 h-16 rounded-xl bg-gradient-to-br from-cyan-500/20 to-zinc-800 flex items-center justify-center ring-2 ring-zinc-800">
              {isNumberInfo ? (
                <Phone className="w-8 h-8 text-zinc-500" />
              ) : (
                <User className="w-8 h-8 text-zinc-500" />
              )}
            </div>
          )}
          {!isNumberInfo && (
            <motion.div
              initial={{ scale: 0 }}
              animate={{ scale: 1 }}
              transition={{ delay: 0.2, type: "spring", stiffness: 300 }}
              className="absolute -bottom-1 -right-1"
            >
              <span className={`px-2 py-0.5 text-xs font-semibold rounded-full ${color} text-zinc-950`}>
                {label}
              </span>
            </motion.div>
          )}
        </div>

        <div className="flex-1 min-w-0">
          <div className="flex items-start justify-between gap-3 mb-2">
            <div className="flex-1 min-w-0">
              <h3 className="font-semibold text-white truncate">{profile.name}</h3>
              {profile.handle && (
                <p className="text-sm text-zinc-400 truncate flex items-center gap-1">
                  <LinkIcon className="w-3 h-3" />
                  @{profile.handle}
                </p>
              )}
            </div>
            <div className="flex flex-col items-end gap-1 flex-shrink-0">
              {!isNumberInfo && profile.confidence !== undefined && (
                <div className="flex items-center gap-1 text-xs text-zinc-500">
                  <span className="font-mono text-white">{Math.round(confidence)}%</span>
                  <span className="text-zinc-600">match</span>
                </div>
              )}
              <span
                className={`px-2 py-0.5 text-[10px] uppercase tracking-wide rounded border ${
                  isNumberInfo
                    ? "border-cyan-500/30 bg-cyan-500/10 text-cyan-400"
                    : "border-amber-500/30 bg-amber-500/10 text-amber-400"
                }`}
              >
                {isNumberInfo ? "Number info" : "Unverified"}
              </span>
            </div>
          </div>

          <div className="space-y-1.5 text-sm text-zinc-400">
            {profile.email && (
              <div className="flex items-center gap-2 truncate">
                <Mail className="w-3 h-3 flex-shrink-0" />
                <span className="truncate">{profile.email}</span>
              </div>
            )}
            {phones.map((p) => (
              <div key={p} className="flex items-center gap-2 truncate">
                <Phone className="w-3 h-3 flex-shrink-0" />
                <span className="truncate">{p}</span>
              </div>
            ))}
            {profile.location && (
              <div className="flex items-center gap-2 truncate">
                <MapPin className="w-3 h-3 flex-shrink-0" />
                <span className="truncate">{profile.location}</span>
              </div>
            )}
            {profile.institution && (
              <div className="flex items-center gap-2 truncate">
                <Building className="w-3 h-3 flex-shrink-0" />
                <span className="truncate">{profile.institution}</span>
              </div>
            )}
          </div>

          {matchedFields.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-1">
              {matchedFields.map((field) => (
                <span
                  key={field}
                  className="px-2 py-0.5 text-xs bg-cyan-500/10 border border-cyan-500/20 rounded text-cyan-400"
                >
                  {field}
                </span>
              ))}
            </div>
          )}

          {profile.bio && (
            <p className="mt-3 text-sm text-zinc-300 line-clamp-3">{profile.bio}</p>
          )}

          {links.length > 0 && (
            <div className="mt-3 flex flex-wrap items-center gap-2">
              {visibleLinks.map((link) => (
                <a
                  key={link.url}
                  href={link.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-zinc-400 bg-zinc-900 border border-zinc-800 rounded-lg hover:border-cyan-500/50 hover:text-cyan-400 transition-colors"
                >
                  {link.label}
                  <ExternalLink className="w-3 h-3" />
                </a>
              ))}
              {links.length > VISIBLE_LINKS && (
                <button
                  type="button"
                  onClick={() => setShowAllLinks(!showAllLinks)}
                  className="text-xs text-zinc-500 hover:text-cyan-400 transition-colors"
                >
                  {showAllLinks ? "Show less" : `+${links.length - VISIBLE_LINKS} more`}
                </button>
              )}
            </div>
          )}
        </div>
      </div>
    </motion.article>
  );
}

function ProfileSkeleton() {
  return (
    <article className="bento-card animate-pulse">
      <div className="flex items-start gap-4">
        <div className="w-16 h-16 rounded-xl bg-zinc-800 flex-shrink-0" />
        <div className="flex-1 space-y-3">
          <div className="h-5 w-3/4 bg-zinc-800 rounded" />
          <div className="h-4 w-1/2 bg-zinc-800 rounded" />
          <div className="h-4 w-1/3 bg-zinc-800 rounded" />
          <div className="h-4 w-2/3 bg-zinc-800 rounded" />
          <div className="h-4 w-full bg-zinc-800 rounded" />
        </div>
      </div>
    </article>
  );
}