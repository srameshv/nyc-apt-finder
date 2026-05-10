import clsx from "clsx";

export function ScoreBar({ score }: { score: number | null }) {
  const pct = score ?? 0;
  const color =
    pct >= 75 ? "bg-green-500" :
    pct >= 50 ? "bg-yellow-400" :
    "bg-red-400";

  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 bg-gray-200 rounded-full h-2">
        <div
          className={clsx("h-2 rounded-full transition-all", color)}
          style={{ width: `${Math.min(100, pct)}%` }}
        />
      </div>
      <span className="text-xs font-mono text-gray-500 w-8 text-right">
        {pct.toFixed(0)}
      </span>
    </div>
  );
}
