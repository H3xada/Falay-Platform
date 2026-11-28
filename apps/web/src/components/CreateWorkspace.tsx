"use client";

import { describeError } from "@zorvak/api-client";
import { useState, type FormEvent } from "react";

import { Alert, Button, Card, TextField } from "@/components/ui";
import { getApiClient } from "@/lib/api";
import { useSession } from "@/lib/session";

function browserTimezone(): string {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
  } catch {
    return "UTC";
  }
}

export function CreateWorkspace() {
  const { refresh, selectWorkspace } = useSession();
  const [name, setName] = useState("");
  const [timezone, setTimezone] = useState(browserTimezone);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fields, setFields] = useState<Record<string, string>>({});

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setFields({});
    const { data, error: apiError } = await getApiClient().POST("/api/v1/organizations", {
      body: { name, timezone },
    });
    setBusy(false);
    if (!data) {
      const parsed = describeError(apiError);
      setFields(Object.fromEntries(parsed.fields.map((f) => [f.field, f.message])));
      if (!parsed.fields.length) setError(parsed.message);
      return;
    }
    selectWorkspace(data.organization_id);
    await refresh();
  }

  return (
    <Card title="Create your workspace">
      <p className="muted">
        A workspace holds your team, its schedules and its tasks. You&apos;ll be its admin and can
        invite others next.
      </p>
      <form onSubmit={submit} noValidate className="form">
        {error && <Alert>{error}</Alert>}
        <TextField
          label="Workspace name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="e.g. Finance Operations"
          error={fields.name}
          required
        />
        <TextField
          label="Timezone"
          value={timezone}
          onChange={(e) => setTimezone(e.target.value)}
          hint="Used to define work weeks. IANA name, e.g. Asia/Dubai."
          error={fields.timezone}
          required
        />
        <Button type="submit" busy={busy}>
          Create workspace
        </Button>
      </form>
    </Card>
  );
}
