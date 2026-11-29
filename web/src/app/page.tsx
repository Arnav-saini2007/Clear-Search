"use client";

import { useState } from "react";
import SearchHero from "@/components/SearchHero";
import ResultsDisplay from "@/components/ResultsDisplay";
import type { SearchResponse } from "@/components/SearchHero";

export default function Home() {
  const [results, setResults] = useState<SearchResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const handleSearchStart = () => {
    setResults(null);
    setIsLoading(true);
  };

  const handleSearchComplete = (data: SearchResponse) => {
    setResults(data);
    setIsLoading(false);
  };

  return (
    <div className="min-h-screen bg-zinc-950 text-white">
      <SearchHero
        onSearchStart={handleSearchStart}
        onSearchComplete={handleSearchComplete}
      />
      <ResultsDisplay data={results} isLoading={isLoading} />
      <footer className="max-w-3xl mx-auto px-4 pb-10 text-center text-xs text-zinc-600">
        Clear Search only aggregates publicly available information. Results are
        automated guesses and may be wrong or belong to someone else. Don&apos;t use
        this tool to harass, stalk or harm anyone.
      </footer>
    </div>
  );
}