"use client";

interface Filters {
  sort: "score" | "price" | "date";
  min_beds: number;
  max_price: number | undefined;
  neighborhood: string;
}

interface Props {
  filters: Filters;
  onChange: (f: Filters) => void;
}

export function FilterBar({ filters, onChange }: Props) {
  return (
    <div className="flex flex-wrap gap-3 bg-white p-3 rounded-lg border border-gray-200 mb-4">
      <label className="flex items-center gap-1.5 text-sm">
        <span className="text-gray-500 text-xs">Sort</span>
        <select
          value={filters.sort}
          onChange={(e) => onChange({ ...filters, sort: e.target.value as Filters["sort"] })}
          className="border border-gray-200 rounded px-2 py-1 text-sm"
        >
          <option value="score">Score</option>
          <option value="price">Price</option>
          <option value="date">Newest</option>
        </select>
      </label>

      <label className="flex items-center gap-1.5 text-sm">
        <span className="text-gray-500 text-xs">Min beds</span>
        <select
          value={filters.min_beds}
          onChange={(e) => onChange({ ...filters, min_beds: Number(e.target.value) })}
          className="border border-gray-200 rounded px-2 py-1 text-sm"
        >
          <option value={0}>Studio+</option>
          <option value={1}>1+</option>
          <option value={2}>2+</option>
          <option value={3}>3+</option>
        </select>
      </label>

      <label className="flex items-center gap-1.5 text-sm">
        <span className="text-gray-500 text-xs">Max price</span>
        <input
          type="number"
          value={filters.max_price ?? ""}
          onChange={(e) =>
            onChange({ ...filters, max_price: e.target.value ? Number(e.target.value) : undefined })
          }
          placeholder="No limit"
          className="border border-gray-200 rounded px-2 py-1 text-sm w-24"
        />
      </label>

      <label className="flex items-center gap-1.5 text-sm">
        <span className="text-gray-500 text-xs">Neighborhood</span>
        <input
          type="text"
          value={filters.neighborhood}
          onChange={(e) => onChange({ ...filters, neighborhood: e.target.value })}
          placeholder="e.g. Williamsburg"
          className="border border-gray-200 rounded px-2 py-1 text-sm w-36"
        />
      </label>
    </div>
  );
}
