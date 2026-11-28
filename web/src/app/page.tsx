"use client";

import { useState } from "react";
import SearchHero from "@/components/SearchHero";
import ResultsDisplay from "@/components/ResultsDisplay";
import type { SearchResponse } from "@/components/SearchHero";

export default function Home() {
  const [results, setResults] = useState<SearchResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const handleSearchComplete = (data: SearchResponse) => {
    setResults(data);
    setIsLoading(false);
  };

  return (
    <div className="min-h-screen bg-zinc-950 text-white">
      <SearchHero onSearchComplete={handleSearchComplete} />
      <ResultsDisplay data={results} isLoading={isLoading} />
    </div>
  );
}
