"use client";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useState, useEffect } from "react";
import { api, type Preferences } from "@/lib/api";

const AMENITY_OPTIONS = [
  "doorman", "elevator", "laundry", "dishwasher", "gym",
  "roof deck", "pets", "parking", "storage", "outdoor space",
];

const NYC_NEIGHBORHOODS = [
  "Williamsburg", "Bushwick", "Crown Heights", "Park Slope", "Astoria",
  "Long Island City", "Upper West Side", "Upper East Side", "Midtown",
  "Chelsea", "Greenwich Village", "East Village", "Lower East Side",
  "Harlem", "Washington Heights", "Hell's Kitchen", "Gramercy",
  "Prospect Heights", "Bedford-Stuyvesant", "Greenpoint",
];

export default function PreferencesPage() {
  const qc = useQueryClient();
  const { data: prefs, isLoading } = useQuery({
    queryKey: ["preferences"],
    queryFn: api.preferences.get,
  });

  const [form, setForm] = useState<Partial<Preferences>>({});
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (prefs) setForm(prefs);
  }, [prefs]);

  const updateMutation = useMutation({
    mutationFn: (body: Partial<Preferences>) => api.preferences.update(body),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["preferences"] });
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    },
  });

  if (isLoading) return <div className="animate-pulse h-64 bg-white rounded-lg" />;

  const totalWeight =
    (form.weight_price ?? 30) +
    (form.weight_neighborhood ?? 25) +
    (form.weight_amenities ?? 20) +
    (form.weight_building_quality ?? 15) +
    (form.weight_move_in_date ?? 10);

  function toggleAmenity(a: string) {
    const current = form.required_amenities ?? [];
    setForm({
      ...form,
      required_amenities: current.includes(a) ? current.filter((x) => x !== a) : [...current, a],
    });
  }

  function toggleNeighborhood(n: string) {
    const current = form.neighborhoods ?? [];
    setForm({
      ...form,
      neighborhoods: current.includes(n) ? current.filter((x) => x !== n) : [...current, n],
    });
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <h1 className="text-lg font-semibold">Preferences</h1>

      <div className="bg-white rounded-lg border border-gray-200 p-5 space-y-4">
        <h2 className="font-medium text-sm">Search filters</h2>

        <label className="block text-sm">
          <span className="text-gray-600 text-xs">Max monthly rent ($)</span>
          <input
            type="number"
            value={form.max_price ?? ""}
            onChange={(e) => setForm({ ...form, max_price: e.target.value ? Number(e.target.value) : undefined })}
            className="mt-1 w-full border border-gray-200 rounded px-3 py-1.5 text-sm"
            placeholder="e.g. 3500"
          />
        </label>

        <label className="block text-sm">
          <span className="text-gray-600 text-xs">Min bedrooms</span>
          <select
            value={form.min_beds ?? 0}
            onChange={(e) => setForm({ ...form, min_beds: Number(e.target.value) })}
            className="mt-1 w-full border border-gray-200 rounded px-3 py-1.5 text-sm"
          >
            <option value={0}>Studio+</option>
            <option value={1}>1+</option>
            <option value={2}>2+</option>
            <option value={3}>3+</option>
          </select>
        </label>

        <label className="block text-sm">
          <span className="text-gray-600 text-xs">Target move-in date</span>
          <input
            type="date"
            value={form.move_in_date ?? ""}
            onChange={(e) => setForm({ ...form, move_in_date: e.target.value || undefined })}
            className="mt-1 w-full border border-gray-200 rounded px-3 py-1.5 text-sm"
          />
        </label>

        <label className="block text-sm">
          <span className="text-gray-600 text-xs">
            Flexibility (±{form.move_in_flexibility_days ?? 14} days)
          </span>
          <input
            type="range"
            min={0}
            max={60}
            value={form.move_in_flexibility_days ?? 14}
            onChange={(e) => setForm({ ...form, move_in_flexibility_days: Number(e.target.value) })}
            className="mt-1 w-full"
          />
        </label>
      </div>

      <div className="bg-white rounded-lg border border-gray-200 p-5 space-y-3">
        <h2 className="font-medium text-sm">Preferred neighborhoods</h2>
        <div className="flex flex-wrap gap-2">
          {NYC_NEIGHBORHOODS.map((n) => (
            <button
              key={n}
              onClick={() => toggleNeighborhood(n)}
              className={`text-xs px-3 py-1 rounded-full border transition-colors ${
                (form.neighborhoods ?? []).includes(n)
                  ? "bg-brand-500 text-white border-brand-500"
                  : "border-gray-200 text-gray-600 hover:bg-gray-50"
              }`}
            >
              {n}
            </button>
          ))}
        </div>
      </div>

      <div className="bg-white rounded-lg border border-gray-200 p-5 space-y-3">
        <h2 className="font-medium text-sm">Required amenities</h2>
        <div className="flex flex-wrap gap-2">
          {AMENITY_OPTIONS.map((a) => (
            <button
              key={a}
              onClick={() => toggleAmenity(a)}
              className={`text-xs px-3 py-1 rounded-full border transition-colors ${
                (form.required_amenities ?? []).includes(a)
                  ? "bg-brand-500 text-white border-brand-500"
                  : "border-gray-200 text-gray-600 hover:bg-gray-50"
              }`}
            >
              {a}
            </button>
          ))}
        </div>
      </div>

      <div className="bg-white rounded-lg border border-gray-200 p-5 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="font-medium text-sm">Scoring weights</h2>
          <span className={`text-xs font-mono ${totalWeight !== 100 ? "text-red-500" : "text-green-600"}`}>
            Total: {totalWeight}/100
          </span>
        </div>
        {(
          [
            ["weight_price", "Price"],
            ["weight_neighborhood", "Neighborhood"],
            ["weight_amenities", "Amenities"],
            ["weight_building_quality", "Building quality"],
            ["weight_move_in_date", "Move-in date"],
          ] as [keyof Preferences, string][]
        ).map(([key, label]) => (
          <label key={key} className="block text-sm">
            <div className="flex justify-between">
              <span className="text-gray-600 text-xs">{label}</span>
              <span className="text-xs font-mono text-gray-500">{form[key] ?? 0}</span>
            </div>
            <input
              type="range"
              min={0}
              max={100}
              value={(form[key] as number) ?? 0}
              onChange={(e) => setForm({ ...form, [key]: Number(e.target.value) })}
              className="mt-1 w-full"
            />
          </label>
        ))}
      </div>

      <div className="bg-white rounded-lg border border-gray-200 p-5 space-y-4">
        <h2 className="font-medium text-sm">Email digest</h2>
        <label className="block text-sm">
          <span className="text-gray-600 text-xs">Email address</span>
          <input
            type="email"
            value={form.email ?? ""}
            onChange={(e) => setForm({ ...form, email: e.target.value || undefined })}
            className="mt-1 w-full border border-gray-200 rounded px-3 py-1.5 text-sm"
            placeholder="you@example.com"
          />
        </label>
        <label className="flex items-center gap-2 text-sm cursor-pointer">
          <input
            type="checkbox"
            checked={form.digest_enabled ?? true}
            onChange={(e) => setForm({ ...form, digest_enabled: e.target.checked })}
            className="rounded border-gray-300"
          />
          <span className="text-gray-700">Receive daily digest</span>
        </label>
      </div>

      <button
        onClick={() => updateMutation.mutate(form)}
        disabled={updateMutation.isPending || totalWeight !== 100}
        className="w-full bg-brand-500 text-white rounded-lg py-2.5 text-sm font-medium hover:bg-brand-600 disabled:opacity-50 transition-colors"
      >
        {saved ? "Saved!" : updateMutation.isPending ? "Saving..." : "Save preferences"}
      </button>
      {totalWeight !== 100 && (
        <p className="text-xs text-red-500 text-center">Weights must sum to 100</p>
      )}
    </div>
  );
}
