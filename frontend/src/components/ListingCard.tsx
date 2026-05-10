"use client";
import Link from "next/link";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, type ListingListItem } from "@/lib/api";
import { ScoreBar } from "./ScoreBar";
import { EnrichmentBadges } from "./EnrichmentBadges";

export function ListingCard({ listing }: { listing: ListingListItem }) {
  const qc = useQueryClient();
  const saveMutation = useMutation({
    mutationFn: () => api.listings.save(listing.id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["pipeline"] }),
  });

  const priceDisplay = listing.price
    ? `$${Math.round(listing.price / 100).toLocaleString()}/mo`
    : "Price unknown";

  return (
    <div className="bg-white rounded-lg border border-gray-200 overflow-hidden flex flex-col">
      {listing.images[0] && (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={listing.images[0]}
          alt={listing.canonical_address}
          className="w-full h-40 object-cover"
        />
      )}
      <div className="p-4 flex flex-col gap-2 flex-1">
        <Link
          href={`/listing/${listing.id}`}
          className="font-semibold text-sm text-gray-900 hover:text-brand-600 leading-snug"
        >
          {/* canonical_address is stored as sanitized plain text — safe to render */}
          {listing.canonical_address}
          {listing.unit && ` #${listing.unit}`}
        </Link>
        <p className="text-xs text-gray-500">
          {listing.neighborhood} {listing.borough && `· ${listing.borough}`}
        </p>
        <p className="text-sm font-semibold text-brand-700">{priceDisplay}</p>
        <p className="text-xs text-gray-500">
          {listing.beds != null ? `${listing.beds} bd` : "?"} ·{" "}
          {listing.baths != null ? `${listing.baths} ba` : "?"}{" "}
          {listing.sqft ? `· ${listing.sqft} sqft` : ""}
        </p>
        {listing.score && (
          <ScoreBar score={Number(listing.score.total_score)} />
        )}
        <EnrichmentBadges rentStabilized={listing.rent_stabilized} />
        {listing.available_date && (
          <p className="text-xs text-gray-400">
            Available {new Date(listing.available_date).toLocaleDateString()}
          </p>
        )}
        <div className="flex gap-2 mt-auto pt-2">
          <button
            onClick={() => saveMutation.mutate()}
            disabled={saveMutation.isPending || saveMutation.isSuccess}
            className="flex-1 text-xs bg-brand-500 text-white rounded px-3 py-1.5 hover:bg-brand-600 disabled:opacity-50 transition-colors"
          >
            {saveMutation.isSuccess ? "Saved" : "Save"}
          </button>
          <Link
            href={`/listing/${listing.id}`}
            className="flex-1 text-xs border border-gray-200 text-gray-600 rounded px-3 py-1.5 hover:bg-gray-50 text-center transition-colors"
          >
            Details
          </Link>
        </div>
      </div>
    </div>
  );
}
