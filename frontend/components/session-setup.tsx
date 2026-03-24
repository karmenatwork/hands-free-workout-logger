"use client";

import { useState, type SyntheticEvent } from "react";

type CreatedSession = {
  id: number;
  title: string;
  user_timezone: string;
  created_at: string;
};

const API_BASE_URL = "http://127.0.0.1:8000/api";

export default function SessionSetup() {
  const [title, setTitle] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [createdSession, setCreatedSession] = useState<CreatedSession | null>(
    null,
  );

  async function handleStartSession(event: SyntheticEvent<HTMLFormElement>) {
    event.preventDefault();

    const trimmedTitle = title.trim();
    const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;

    setIsSubmitting(true);
    setErrorMessage(null);

    try {
      const response = await fetch(`${API_BASE_URL}/sessions`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          user_timezone: timezone,
          ...(trimmedTitle ? { title: trimmedTitle } : {}),
        }),
      });

      if (!response.ok) {
        const data = await response.json().catch(() => null);
        const message = data?.detail ?? "Failed to start a workout session.";
        throw new Error(message);
      }

      const session = (await response.json()) as CreatedSession;
      setCreatedSession(session);
      setTitle(session.title);
    } catch (error) {
      setCreatedSession(null);
      setErrorMessage(
        error instanceof Error ? error.message : "Something went wrong.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }
  return (
    <>
      <section className="space-y-6">
        <div className="rounded-2xl border border-border bg-panel-strong p-5">
          <div className="mb-4">
            <h2 className="text-lg font-semibold">Session Setup</h2>
            <p className="mt-1 text-sm text-muted">
              Create a workout session before submitting events.
            </p>
          </div>

          <form className="space-y-4" onSubmit={handleStartSession}>
            <label className="block">
              <span className="mb-2 block text-sm font-medium text-muted-strong">
                Session Title (optional)
              </span>
              <input
                type="text"
                value={title}
                onChange={(event) => setTitle(event.target.value)}
                placeholder="Leg Day"
                className="w-full rounded-2xl border border-border bg-input px-4 py-3 text-sm text-foreground outline-none transition placeholder:text-muted focus:border-accent-soft"
              />
            </label>
            <p className="text-sm text-muted">
              Leave the title blank to use the default session title.
            </p>
            {errorMessage ? (
              <p className="rounded-2xl border border-red-400/30 bg-red-500/10 px-4 py-3 text-sm text-red-100">
                {errorMessage}
              </p>
            ) : null}
            {createdSession ? (
              <div className="rounded-2xl border border-border-strong bg-success/10 px-4 py-4 text-sm">
                <p className="font-medium text-success-soft">
                  Session started.
                </p>
                <p className="mt-2 text-muted-strong">
                  ID: {createdSession.id}
                </p>
                <p className="text-muted-strong">
                  Title: {createdSession.title}
                </p>
                <p className="text-muted-strong">
                  Timezone: {createdSession.user_timezone}
                </p>
              </div>
            ) : null}

            <button
              type="submit"
              disabled={isSubmitting}
              className="inline-flex items-center justify-center rounded-2xl bg-accent px-4 py-3 text-sm font-semibold text-white transition hover:bg-accent-soft"
            >
              {isSubmitting ? "Starting..." : "Start Session"}
            </button>
          </form>
        </div>

        <div className="rounded-2xl border border-border bg-panel-strong p-5">
          <div className="mb-4">
            <h2 className="text-lg font-semibold">Workout Event</h2>
            <p className="mt-1 text-sm text-muted">
              Example: “Squat, 135 pounds for 8” or “I got 7”.
            </p>
          </div>

          <div className="space-y-4">
            <label className="block">
              <span className="mb-2 block text-sm font-medium text-muted-strong">
                Workout Message
              </span>
              <textarea
                rows={4}
                placeholder="Describe what you just did..."
                className="w-full resize-none rounded-2xl border border-border bg-input px-4 py-3 text-sm text-foreground outline-none transition placeholder:text-muted focus:border-accent-soft"
              />
            </label>

            <button
              type="button"
              className="inline-flex items-center justify-center rounded-2xl border border-border-strong bg-success px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-success-soft"
            >
              Submit
            </button>
          </div>
        </div>

        <div className="rounded-2xl border border-border bg-panel-strong p-5">
          <h2 className="text-lg font-semibold">Latest Result</h2>
          <p className="mt-3 rounded-2xl border border-dashed border-border px-4 py-3 text-sm text-muted">
            Event results will appear here after you submit a workout message.
          </p>
        </div>
      </section>
    </>
  );
}
