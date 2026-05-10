const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

// Basic auth credentials stored in memory (set once at app startup)
let _authHeader = "";

export function setCredentials(username: string, password: string) {
  _authHeader = "Basic " + btoa(`${username}:${password}`);
}

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      Authorization: _authHeader,
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    throw new Error(`API ${res.status}: ${await res.text()}`);
  }
  return res.json() as Promise<T>;
}

// ---- Types ----

export interface ListingScore {
  total_score: number | null;
  price_score: number | null;
  neighborhood_score: number | null;
  amenities_score: number | null;
  building_quality_score: number | null;
  move_in_date_score: number | null;
  computed_at: string;
}

export interface ListingListItem {
  id: string;
  canonical_address: string;
  unit: string | null;
  neighborhood: string | null;
  borough: string | null;
  price: number | null;
  beds: number | null;
  baths: number | null;
  sqft: number | null;
  amenities: string[];
  available_date: string | null;
  images: string[];
  rent_stabilized: boolean | null;
  first_seen_at: string;
  score: ListingScore | null;
}

export interface ListingSource {
  platform: string;
  source_url: string;
  source_id: string | null;
  scraped_at: string;
}

export interface Listing extends ListingListItem {
  latitude: number | null;
  longitude: number | null;
  description: string | null;
  year_built: number | null;
  floors: number | null;
  is_active: boolean;
  sources: ListingSource[];
}

export interface PipelineEntry {
  id: string;
  listing_id: string;
  stage: "saved" | "contacted" | "toured" | "decided";
  decision: string | null;
  notes: string | null;
  contacted_at: string | null;
  tour_scheduled_at: string | null;
  decided_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface Preferences {
  id: string;
  user_id: string;
  max_price: number | null;
  min_beds: number;
  neighborhoods: string[];
  required_amenities: string[];
  move_in_date: string | null;
  move_in_flexibility_days: number;
  weight_price: number;
  weight_neighborhood: number;
  weight_amenities: number;
  weight_building_quality: number;
  weight_move_in_date: number;
  email: string | null;
  digest_enabled: boolean;
}

// ---- API calls ----

export const api = {
  listings: {
    list: (params?: {
      page?: number;
      limit?: number;
      min_beds?: number;
      max_price?: number;
      neighborhood?: string;
      sort?: "score" | "price" | "date";
    }) => {
      const qs = new URLSearchParams();
      if (params?.page) qs.set("page", String(params.page));
      if (params?.limit) qs.set("limit", String(params.limit));
      if (params?.min_beds != null) qs.set("min_beds", String(params.min_beds));
      if (params?.max_price != null) qs.set("max_price", String(params.max_price));
      if (params?.neighborhood) qs.set("neighborhood", params.neighborhood);
      if (params?.sort) qs.set("sort", params.sort);
      return apiFetch<ListingListItem[]>(`/api/listings?${qs}`);
    },
    get: (id: string) => apiFetch<Listing>(`/api/listings/${id}`),
    save: (id: string) =>
      apiFetch<{ status: string }>(`/api/listings/${id}/save`, { method: "POST" }),
  },

  pipeline: {
    list: (stage?: string) => {
      const qs = stage ? `?stage=${stage}` : "";
      return apiFetch<PipelineEntry[]>(`/api/pipeline${qs}`);
    },
    advance: (id: string) =>
      apiFetch<PipelineEntry>(`/api/pipeline/${id}/advance`, { method: "POST" }),
    update: (id: string, body: Partial<PipelineEntry>) =>
      apiFetch<PipelineEntry>(`/api/pipeline/${id}`, {
        method: "PATCH",
        body: JSON.stringify(body),
      }),
    remove: (id: string) =>
      fetch(`${API_URL}/api/pipeline/${id}`, {
        method: "DELETE",
        headers: { Authorization: _authHeader },
      }),
  },

  preferences: {
    get: () => apiFetch<Preferences>("/api/preferences"),
    update: (body: Partial<Preferences>) =>
      apiFetch<Preferences>("/api/preferences", {
        method: "PUT",
        body: JSON.stringify(body),
      }),
  },

  scrape: {
    run: () => apiFetch<{ status: string }>("/api/scrape/run", { method: "POST" }),
    status: () => apiFetch<Record<string, string | null>>("/api/scrape/status"),
  },
};
