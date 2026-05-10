"use client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  DndContext,
  closestCenter,
  PointerSensor,
  useSensor,
  useSensors,
  type DragEndEvent,
} from "@dnd-kit/core";
import {
  SortableContext,
  useSortable,
  verticalListSortingStrategy,
} from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import { api, type PipelineEntry } from "@/lib/api";
import Link from "next/link";

const STAGES = ["saved", "contacted", "toured", "decided"] as const;
const STAGE_LABELS: Record<string, string> = {
  saved: "Saved",
  contacted: "Contacted",
  toured: "Toured",
  decided: "Decided",
};

function PipelineCard({ entry }: { entry: PipelineEntry }) {
  const qc = useQueryClient();
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } =
    useSortable({ id: entry.id });

  const removeMutation = useMutation({
    mutationFn: () => api.pipeline.remove(entry.id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["pipeline"] }),
  });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.5 : 1,
  };

  return (
    <div
      ref={setNodeRef}
      style={style}
      className="bg-white border border-gray-200 rounded p-3 cursor-grab active:cursor-grabbing text-sm shadow-sm"
      {...attributes}
      {...listeners}
    >
      <Link
        href={`/listing/${entry.listing_id}`}
        className="font-medium text-gray-800 hover:text-brand-600 text-xs block mb-1"
        onClick={(e) => e.stopPropagation()}
      >
        View listing ↗
      </Link>
      {entry.notes && (
        <p className="text-xs text-gray-500 mt-1 truncate">{entry.notes}</p>
      )}
      {entry.decision && (
        <span className={`text-xs px-1.5 py-0.5 rounded mt-1 inline-block font-medium ${
          entry.decision === "apply" ? "bg-green-100 text-green-700" : "bg-red-100 text-red-700"
        }`}>
          {entry.decision}
        </span>
      )}
      <button
        onClick={() => removeMutation.mutate()}
        className="mt-2 text-xs text-gray-400 hover:text-red-500"
      >
        Remove
      </button>
    </div>
  );
}

export function PipelineBoard() {
  const qc = useQueryClient();
  const { data: entries = [] } = useQuery({
    queryKey: ["pipeline"],
    queryFn: () => api.pipeline.list(),
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, stage }: { id: string; stage: string }) =>
      api.pipeline.update(id, { stage: stage as PipelineEntry["stage"] }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["pipeline"] }),
  });

  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 5 } }));

  function onDragEnd(event: DragEndEvent) {
    const { active, over } = event;
    if (!over || active.id === over.id) return;

    const entryId = String(active.id);
    const targetStage = String(over.id);
    if (STAGES.includes(targetStage as (typeof STAGES)[number])) {
      updateMutation.mutate({ id: entryId, stage: targetStage });
    }
  }

  const byStage = (stage: string) => entries.filter((e) => e.stage === stage);

  return (
    <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={onDragEnd}>
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {STAGES.map((stage) => (
          <div key={stage} className="bg-gray-100 rounded-lg p-3">
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-medium text-sm text-gray-700">{STAGE_LABELS[stage]}</h3>
              <span className="text-xs bg-white text-gray-500 px-1.5 py-0.5 rounded-full">
                {byStage(stage).length}
              </span>
            </div>
            <SortableContext
              items={byStage(stage).map((e) => e.id)}
              strategy={verticalListSortingStrategy}
            >
              {/* Drop target with stage id */}
              <div id={stage} className="space-y-2 min-h-16">
                {byStage(stage).map((entry) => (
                  <PipelineCard key={entry.id} entry={entry} />
                ))}
              </div>
            </SortableContext>
          </div>
        ))}
      </div>
    </DndContext>
  );
}
