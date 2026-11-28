"use client";

import { useState, useCallback, KeyboardEvent, ChangeEvent, FormEvent } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Search, ChevronDown, ChevronUp, User, Mail, Link, MapPin, X, Loader2 } from "lucide-react";

type SearchType = "name" | "email" | "handle" | "unknown";

export interface SearchData {
  query: string;
  type: SearchType;
  context: {
    usernames: string;
    location: string;
    email: string;
  };
}

export interface SearchPayload {
  query: string;
  query_type: SearchType;
  usernames: string[];
  location: string;
  email: string;
}

export interface Profile {
  id: string;
  name: string;
  handle?: string;
  email?: string;
  location?: string;
  institution?: string;
  bio?: string;
  avatar?: string;
  links?: { label: string; url: string }[];
  confidence?: number;
  matchedFields?: string[];
}

export interface SearchResponse {
  profiles: Profile[];
  status: "success" | "error" | "pending";
  aiSummary?: string;
  searchId?: string;
}

const BADGE_LABELS: Record<SearchType, string> = {
  name: "Name",
  email: "Email",
  handle: "Handle",
  unknown: "Search",
};

const BADGE_ICONS: Record<SearchType, React.ReactNode> = {
  name: <User className="w-3 h-3" />,
  email: <Mail className="w-3 h-3" />,
  handle: <Link className="w-3 h-3" />,
  unknown: <Search className="w-3 h-3" />,
};

const detectSearchType = (query: string): SearchType => {
  const trimmed = query.trim();
  if (!trimmed) return "unknown";
  if (trimmed.includes("@") && trimmed.includes(".")) return "email";
  if (trimmed.startsWith("@") || /^[a-zA-Z0-9_]+$/.test(trimmed)) return "handle";
  return "name";
};

interface SearchHeroProps {
  onSearchComplete?: (data: SearchResponse) => void;
}

export default function SearchHero({ onSearchComplete }: SearchHeroProps) {
  const [query, setQuery] = useState("");
  const [searchType, setSearchType] = useState<SearchType>("unknown");
  const [isExpanded, setIsExpanded] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [context, setContext] = useState({
    usernames: "",
    location: "",
    email: "",
  });

  const handleQueryChange = useCallback((e: ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value;
    setQuery(value);
    setSearchType(detectSearchType(value));
  }, []);

  const handleContextChange = useCallback((field: keyof typeof context, value: string) => {
    setContext((prev) => ({ ...prev, [field]: value }));
  }, []);

  const buildPayload = useCallback((): SearchPayload => {
    const usernamesArray = context.usernames
      .split(",")
      .map((u) => u.trim())
      .filter((u) => u.length > 0);

    return {
      query: query.trim(),
      query_type: searchType,
      usernames: usernamesArray,
      location: context.location.trim(),
      email: context.email.trim(),
    };
  }, [query, searchType, context]);

  const handleSubmit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!query.trim() || isSubmitting) return;

    setIsSubmitting(true);
    const payload = buildPayload();

    try {
      const response = await fetch("http://127.0.0.1:8001/api/search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (!response.ok) throw new Error("Search failed");
      const data: SearchResponse = await response.json();
      onSearchComplete?.(data);
    } catch (error) {
      console.error("Search error:", error);
      onSearchComplete?.({
        profiles: [],
        status: "error",
        aiSummary: error instanceof Error ? error.message : "Search failed",
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e as unknown as FormEvent<HTMLFormElement>);
    }
  };

  const clearAll = () => {
    setQuery("");
    setSearchType("unknown");
    setContext({ usernames: "", location: "", email: "" });
  };

  const hasContext = context.usernames || context.location || context.email;

  return (
    <section className="relative w-full max-w-4xl mx-auto px-4 py-16 sm:py-24">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, ease: "easeOut" }}
        className="bg-zinc-950/50 backdrop-blur-xl border border-zinc-800 rounded-2xl p-8 sm:p-10 dark:bg-zinc-950/50"
      >
        <div className="text-center mb-10">
          <motion.h1
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1, duration: 0.4 }}
            className="text-4xl sm:text-5xl font-bold tracking-tight text-white"
          >
            Clear Search
          </motion.h1>
          <motion.p
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2, duration: 0.4 }}
            className="mt-3 text-lg text-zinc-400 max-w-2xl mx-auto"
          >
            Find anyone by name, email, or handle. Add context to refine results.
          </motion.p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-6">
          <div className="relative">
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: 0.3, duration: 0.3 }}
              className="relative"
            >
              <label htmlFor="search-input" className="sr-only">
                Search query
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-4 flex items-center pointer-events-none">
                  <Search className="w-5 h-5 text-zinc-500" aria-hidden="true" />
                </div>
                <input
                  id="search-input"
                  type="search"
                  value={query}
                  onChange={handleQueryChange}
                  onKeyDown={handleKeyDown}
                  placeholder="Search by name, email, or @handle..."
                  className="w-full h-14 pl-12 pr-16 py-3 text-lg bg-zinc-900 border border-zinc-800 rounded-xl text-white placeholder-zinc-600 focus:outline-none focus:ring-2 focus:ring-cyan-500 focus:border-transparent transition-all duration-200"
                  autoComplete="off"
                  autoFocus
                />
                {query && (
                  <motion.button
                    type="button"
                    onClick={clearAll}
                    whileHover={{ scale: 1.1 }}
                    whileTap={{ scale: 0.9 }}
                    className="absolute right-4 top-1/2 -translate-y-1/2 p-1 text-zinc-500 hover:text-zinc-300 transition-colors"
                    aria-label="Clear search"
                  >
                    <X className="w-5 h-5" />
                  </motion.button>
                )}
              </div>
            </motion.div>

            <AnimatePresence mode="wait">
              {query && (
                <motion.div
                  initial={{ opacity: 0, y: -8 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -8 }}
                  transition={{ duration: 0.2 }}
                  className="mt-3 flex items-center justify-center gap-2 flex-wrap"
                >
                  <motion.span
                    initial={{ opacity: 0, scale: 0.8 }}
                    animate={{ opacity: 1, scale: 1 }}
                    className="inline-flex items-center gap-1.5 px-3 py-1 bg-cyan-500/20 border border-cyan-500/30 rounded-full text-cyan-400 text-sm font-medium"
                  >
                    {BADGE_ICONS[searchType]}
                    <span>{BADGE_LABELS[searchType]}</span>
                    <span className="w-1 h-1 rounded-full bg-cyan-400" aria-hidden="true" />
                  </motion.span>
                  {searchType !== "unknown" && (
                    <motion.span
                      initial={{ opacity: 0, scale: 0.8 }}
                      animate={{ opacity: 1, scale: 1 }}
                      className="text-zinc-500 text-xs uppercase tracking-wider"
                    >
                      Auto-detected
                    </motion.span>
                  )}
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          <AnimatePresence mode="wait">
            <motion.button
              type="button"
              onClick={() => setIsExpanded(!isExpanded)}
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              className="w-full flex items-center justify-center gap-2 px-4 py-3 bg-zinc-900 border border-zinc-800 rounded-xl text-zinc-300 hover:border-zinc-700 hover:bg-zinc-800 transition-all duration-200"
            >
              <span className="font-medium">{isExpanded ? "Hide context" : "+ Add context (Optional)"}</span>
              <motion.span
                animate={{ rotate: isExpanded ? 180 : 0 }}
                transition={{ duration: 0.2 }}
              >
                {isExpanded ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
              </motion.span>
            </motion.button>
          </AnimatePresence>

          <AnimatePresence mode="wait">
            {isExpanded && (
              <motion.div
                initial={{ opacity: 0, height: 0, y: -10 }}
                animate={{ opacity: 1, height: "auto", y: 0 }}
                exit={{ opacity: 0, height: 0, y: -10 }}
                transition={{ duration: 0.3, ease: "easeInOut" }}
                className="space-y-4 pt-2 border-t border-zinc-800"
              >
                <div className="grid gap-4 sm:grid-cols-2">
                  <ContextInput
                    label="Known Usernames / Social Links"
                    placeholder="@twitter, github.com/user, linkedin.com/in/..."
                    value={context.usernames}
                    onChange={(v) => handleContextChange("usernames", v)}
                    icon={<Link className="w-4 h-4" />}
                    hint="Comma-separated profiles"
                  />
                  <ContextInput
                    label="Location / Institution"
                    placeholder="San Francisco, CA / Stanford University"
                    value={context.location}
                    onChange={(v) => handleContextChange("location", v)}
                    icon={<MapPin className="w-4 h-4" />}
                    hint="City, company, school, etc."
                  />
                </div>
                <ContextInput
                  label="Linked Email"
                  placeholder="contact@example.com"
                  value={context.email}
                  onChange={(v) => handleContextChange("email", v)}
                  icon={<Mail className="w-4 h-4" />}
                  type="email"
                  hint="Verified email for cross-reference"
                />
                {hasContext && (
                  <motion.p
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    className="text-xs text-zinc-500 text-center"
                  >
                    Context will be included in search payload
                  </motion.p>
                )}
              </motion.div>
            )}
          </AnimatePresence>

          <motion.button
            type="submit"
            disabled={!query.trim() || isSubmitting}
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            className="w-full h-14 bg-cyan-500 text-zinc-950 font-semibold text-lg rounded-xl flex items-center justify-center gap-2 transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed hover:bg-cyan-400 focus:outline-none focus:ring-2 focus:ring-cyan-500 focus:ring-offset-2 focus:ring-offset-zinc-950"
          >
            <AnimatePresence mode="wait">
              {isSubmitting ? (
                <motion.div
                  key="loading"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  className="flex items-center gap-2"
                >
                  <Loader2 className="w-5 h-5 animate-spin" />
                  <span>Searching...</span>
                </motion.div>
              ) : (
                <motion.div
                  key="search"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  className="flex items-center gap-2"
                >
                  <Search className="w-5 h-5" />
                  <span>Search</span>
                </motion.div>
              )}
            </AnimatePresence>
          </motion.button>

          {hasContext && (
            <motion.p
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="text-center text-xs text-zinc-500"
            >
              Payload preview:{' '}
              <code className="bg-zinc-900 px-2 py-0.5 rounded font-mono text-cyan-400">
                {JSON.stringify(buildPayload(), null, 2)}
              </code>
            </motion.p>
          )}
        </form>
      </motion.div>
    </section>
  );
}

interface ContextInputProps {
  label: string;
  placeholder: string;
  value: string;
  onChange: (value: string) => void;
  icon: React.ReactNode;
  type?: string;
  hint: string;
}

function ContextInput({ label, placeholder, value, onChange, icon, type = "text", hint }: ContextInputProps) {
  return (
    <div className="space-y-1.5">
      <label className="flex items-center gap-2 text-sm font-medium text-zinc-300">
        <span className="text-zinc-500">{icon}</span>
        {label}
      </label>
      <input
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        className="w-full h-11 px-4 bg-zinc-900 border border-zinc-800 rounded-xl text-white placeholder-zinc-600 focus:outline-none focus:ring-2 focus:ring-cyan-500 focus:border-transparent transition-all duration-200"
      />
      <p className="text-xs text-zinc-600 ml-6">{hint}</p>
    </div>
  );
}