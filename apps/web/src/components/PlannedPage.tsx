import { EmptyState } from "@/components/EmptyState";
import { PageHeader } from "@/components/PageHeader";

/** Honest placeholder for destinations whose features are not implemented yet. */
export function PlannedPage({
  title,
  description,
  task,
  summary,
}: {
  title: string;
  description: string;
  task: string;
  summary: string;
}) {
  return (
    <>
      <PageHeader title={title} description={description} />
      <EmptyState title="Not available yet">
        <p>{summary}</p>
        <p>
          Planned in backlog task <strong>{task}</strong>. No data is shown here because none is
          calculated yet.
        </p>
      </EmptyState>
    </>
  );
}
