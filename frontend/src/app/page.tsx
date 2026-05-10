"use client";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { ListingCard } from "@/components/ListingCard";
import { FilterBar } from "@/components/FilterBar";

interface Filters {
  sort: "score" | "price" | "date";
  min_beds: number;
  max_price: number | undefined;
  neighborhood: string;
}

const DEFAULT_FILTERS: Filters = {
  sort: "score",
  min_beds: 0,
  max_price: undefined,
  neighborhood: "",
};

export default function ListingsPage() {
  const [filters, setFilters] = useState<Filters>(DEFAULT_FILTERS);
  const [page, setPage] = useState(1);

  const { data: listings, isLoading, isError } = useQuery({
    queryKey: ["listings", filters, page],
    queryFn: () =>
      api.listings.list({
        sort: filters.sort,
        min_beds: filters.min_beds || undefined,
        max_price: filters.max_price,
        neighborhood: filters.neighborhood || undefined,
        page,
        limit: 24,
      }),
  });

  function handleFilterChange(f: Filters) {
    setFilters(f);
    setPage(1);
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-lg font-semibold">Listings</h1>
        {listings && (
          <span className="text-sm text-gray-500">{listings.length} shown</span>
        )}
      </div>

      <FilterBar filters={filters} onChange={handleFilterChange} />

      {isLoading && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {Array.from({ length: 8 }).map((_, i) => (
            <div key={i} className="bg-white rounded-lg border border-gray-200 h-64 animate-pulse" />
          ))}
        </div>
      )}

      {isError && (
        <p className="text-red-500 text-sm">Failed to load listings. Check API connection.</p>
      )}

      {listings && (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
            {listings.map((listing) => (
              <ListingCard key={listing.id} listing={listing} />
            ))}
          </div>
          {listings.length === 24 && (
            <div className="flex justify-center mt-6">
              <button
                onClick={() => setPage((p) => p + 1)}
                className="px-4 py-2 bg-white border border-gray-200 rounded text-sm hover:bg-gray-50"
              >
                Load more
              </button>
            </div>
          )}
          {listings.length === 0 && (
            <p className="text-center text-gray-400 py-16 text-sm">
              No listings found. Try running a scrape or adjusting filters.
            </p>
          )}
        </>
      )}
    </div>
  );
}
