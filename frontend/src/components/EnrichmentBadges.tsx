import clsx from "clsx";

interface Props {
  hpdViolations?: number;
  bedbugCount?: number;
  complaints311?: number;
  rentStabilized?: boolean | null;
}

export function EnrichmentBadges({ hpdViolations, bedbugCount, complaints311, rentStabilized }: Props) {
  return (
    <div className="flex flex-wrap gap-1">
      {rentStabilized && (
        <span className="text-xs bg-green-100 text-green-700 px-2 py-0.5 rounded-full font-medium">
          Rent Stabilized
        </span>
      )}
      {(hpdViolations ?? 0) > 0 && (
        <span className={clsx(
          "text-xs px-2 py-0.5 rounded-full font-medium",
          (hpdViolations ?? 0) >= 5 ? "bg-red-100 text-red-700" : "bg-orange-100 text-orange-700"
        )}>
          {hpdViolations} HPD violation{(hpdViolations ?? 0) !== 1 ? "s" : ""}
        </span>
      )}
      {(bedbugCount ?? 0) > 0 && (
        <span className="text-xs bg-red-100 text-red-700 px-2 py-0.5 rounded-full font-medium">
          {bedbugCount} bedbug report{(bedbugCount ?? 0) !== 1 ? "s" : ""}
        </span>
      )}
      {(complaints311 ?? 0) > 5 && (
        <span className="text-xs bg-yellow-100 text-yellow-700 px-2 py-0.5 rounded-full font-medium">
          {complaints311} 311 complaints
        </span>
      )}
    </div>
  );
}
