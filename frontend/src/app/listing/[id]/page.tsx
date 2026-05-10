"use client";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { ScoreBar } from "@/components/ScoreBar";
import { EnrichmentBadges } from "@/components/EnrichmentBadges";
import Link from "next/link";

const PLATFORM_LABELS: Record<string, string> = {
  streeteasy: "StreetEasy",
  zillow: "Zillow",
  apartments_com: "Apartments.com",
  zumper: "Zumper",
  craigslist: "Craigslist",
  renthop: "RentHop",
};

export default function ListingDetailPage({ params }: { params: { id: string } }) {
  const qc = useQueryClient();
  const { data: listing, isLoading, isError } = useQuery({
    queryKey: ["listing", params.id],
    queryFn: () => api.listings.get(params.id),
  });

  const saveMutation = useMutation({
    mutationFn: () => api.listings.save(params.id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["pipeline"] }),
  });

  if (isLoading) {
    return <div className="animate-pulse h-64 bg-white rounded-lg" />;
  }
  if (isError || !listing) {
    return <p className="text-red-500">Listing not found.</p>;
  }

  const price = listing.price ? `$${Math.round(listing.price / 100).toLocaleString()}/mo` : "Price unknown";
  const score = listing.score ? Number(listing.score.total_score) : null;

  return (
    <div className="max-w-3xl mx-auto">
      <Link href="/" className="text-sm text-brand-600 hover:underline mb-4 inline-block">
        ← Back to listings
      </Link>

      {/* Image gallery */}
      {listing.images.length > 0 && (
        <div className="flex gap-2 overflow-x-auto mb-4 rounded-lg">
          {listing.images.slice(0, 5).map((url, i) => (
            // Safe: images are CDN URLs stored as-is; rendered directly by browser
            // eslint-disable-next-line @next/next/no-img-element
            <img
              key={i}
              src={url}
              alt={`${listing.canonical_address} photo ${i + 1}`}
              className="w-64 h-44 object-cover rounded-lg flex-shrink-0"
            />
          ))}
        </div>
      )}

      <div className="bg-white rounded-lg border border-gray-200 p-6 space-y-4">
        <div>
          <h1 className="text-xl font-bold">
            {/* Safe: plain text from DB, sanitized by bleach before storage */}
            {listing.canonical_address}
            {listing.unit && ` #${listing.unit}`}
          </h1>
          <p className="text-gray-500 text-sm mt-1">
            {listing.neighborhood} {listing.borough && `· ${listing.borough}`}
          </p>
        </div>

        <div className="flex flex-wrap gap-4 text-sm">
          <span className="font-semibold text-brand-700 text-lg">{price}</span>
          <span className="text-gray-600">
            {listing.beds != null ? `${listing.beds} bed` : "?"} ·{" "}
            {listing.baths != null ? `${listing.baths} bath` : "?"}
            {listing.sqft ? ` · ${listing.sqft} sqft` : ""}
          </span>
          {listing.year_built && (
            <span className="text-gray-500">Built {listing.year_built}</span>
          )}
          {listing.floors && (
            <span className="text-gray-500">{listing.floors} floors</span>
          )}
        </div>

        <EnrichmentBadges rentStabilized={listing.rent_stabilized} />

        {listing.available_date && (
          <p className="text-sm text-gray-500">
            Available {new Date(listing.available_date).toLocaleDateString()}
          </p>
        )}

        {listing.description && (
          <div>
            <h2 className="font-medium text-sm mb-1">Description</h2>
            {/* Safe: description sanitized with bleach (tags=[], strip=True) before storage */}
            <p className="text-sm text-gray-700 whitespace-pre-wrap">{listing.description}</p>
          </div>
        )}

        {/* Score breakdown */}
        {listing.score && (
          <div>
            <h2 className="font-medium text-sm mb-2">Score breakdown</h2>
            <div className="space-y-2">
              {[
                { label: "Overall", value: score },
                { label: "Price", value: Number(listing.score.price_score) },
                { label: "Neighborhood", value: Number(listing.score.neighborhood_score) },
                { label: "Amenities", value: Number(listing.score.amenities_score) },
                { label: "Building quality", value: Number(listing.score.building_quality_score) },
                { label: "Move-in date", value: Number(listing.score.move_in_date_score) },
              ].map(({ label, value }) => (
                <div key={label} className="flex items-center gap-3">
                  <span className="text-xs text-gray-500 w-28">{label}</span>
                  <div className="flex-1">
                    <ScoreBar score={value} />
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Amenities */}
        {listing.amenities.length > 0 && (
          <div>
            <h2 className="font-medium text-sm mb-2">Amenities</h2>
            <div className="flex flex-wrap gap-1">
              {listing.amenities.map((a) => (
                <span key={a} className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded">
                  {a}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Source links */}
        {listing.sources.length > 0 && (
          <div>
            <h2 className="font-medium text-sm mb-2">Sources</h2>
            <div className="flex flex-wrap gap-2">
              {listing.sources.map((src) => (
                <a
                  key={src.source_url}
                  href={src.source_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-xs border border-gray-200 px-3 py-1 rounded hover:bg-gray-50 text-brand-600"
                >
                  {PLATFORM_LABELS[src.platform] ?? src.platform} ↗
                </a>
              ))}
            </div>
          </div>
        )}

        <button
          onClick={() => saveMutation.mutate()}
          disabled={saveMutation.isPending || saveMutation.isSuccess}
          className="w-full bg-brand-500 text-white rounded-lg py-2.5 text-sm font-medium hover:bg-brand-600 disabled:opacity-50 transition-colors"
        >
          {saveMutation.isSuccess ? "Saved to pipeline" : "Save to pipeline"}
        </button>
      </div>
    </div>
  );
}
