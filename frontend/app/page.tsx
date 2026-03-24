export default function Home() {
  return (
    <main className="min-h-screen px-4 py-10 text-foreground sm:px-6 lg:px-8">
      <div className="mx-auto flex w-full max-w-6xl flex-col gap-6">
        <section className="overflow-hidden rounded-3xl border border-border bg-panel shadow-2xl shadow-black/20 backdrop-blur">
          <div className="border-b border-border px-6 py-8 sm:px-8">
            <div className="inline-flex items-center rounded-full border border-border-strong bg-success/10 px-3 py-1 text-xs font-medium uppercase tracking-[0.24em] text-success-soft">
              Minimal Frontend MVP
            </div>
            <h1 className="mt-4 text-3xl font-semibold tracking-tight sm:text-4xl">
              Hands-Free Workout Logger
            </h1>
            <p className="mt-3 max-w-2xl text-sm leading-6 text-muted sm:text-base">
              Start a session, log your sets with natural language, and keep the
              session details visible in one simple screen.
            </p>
          </div>

          <div className="grid gap-6 px-6 py-6 sm:px-8 lg:grid-cols-[1.1fr_0.9fr]">
            <section className="space-y-6">
              <div className="rounded-2xl border border-border bg-panel-strong p-5">
                <div className="mb-4">
                  <h2 className="text-lg font-semibold">Session Setup</h2>
                  <p className="mt-1 text-sm text-muted">
                    Create a workout session before submitting events.
                  </p>
                </div>

                <div className="space-y-4">
                  <label className="block">
                    <span className="mb-2 block text-sm font-medium text-muted-strong">
                      Session Title
                    </span>
                    <input
                      type="text"
                      placeholder="Leg Day"
                      className="w-full rounded-2xl border border-border bg-input px-4 py-3 text-sm text-foreground outline-none transition placeholder:text-muted focus:border-accent-soft"
                    />
                  </label>

                  <button
                    type="button"
                    className="inline-flex items-center justify-center rounded-2xl bg-accent px-4 py-3 text-sm font-semibold text-white transition hover:bg-accent-soft"
                  >
                    Start Session
                  </button>
                </div>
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
                  Event results will appear here after you submit a workout
                  message.
                </p>
              </div>
            </section>

            <section className="space-y-6">
              <div className="rounded-2xl border border-border bg-panel-strong p-5">
                <div className="mb-4">
                  <h2 className="text-lg font-semibold">Session Details</h2>
                  <p className="mt-1 text-sm text-muted">
                    Active session information will appear here.
                  </p>
                </div>

                <dl className="space-y-3">
                  <div className="flex items-center justify-between gap-4 rounded-2xl border border-border px-4 py-3">
                    <dt className="text-sm text-muted">Session ID</dt>
                    <dd className="text-sm font-medium text-muted-strong">
                      No active session
                    </dd>
                  </div>
                  <div className="flex items-center justify-between gap-4 rounded-2xl border border-border px-4 py-3">
                    <dt className="text-sm text-muted">Title</dt>
                    <dd className="text-sm font-medium text-muted-strong">
                      Not started
                    </dd>
                  </div>
                  <div className="flex items-center justify-between gap-4 rounded-2xl border border-border px-4 py-3">
                    <dt className="text-sm text-muted">Created At</dt>
                    <dd className="text-sm font-medium text-muted-strong">-</dd>
                  </div>
                  <div className="flex items-center justify-between gap-4 rounded-2xl border border-border px-4 py-3">
                    <dt className="text-sm text-muted">Timezone</dt>
                    <dd className="text-sm font-medium text-muted-strong">-</dd>
                  </div>
                </dl>
              </div>

              <div className="rounded-2xl border border-border bg-panel-strong p-5">
                <div className="mb-4 flex items-center justify-between gap-3">
                  <div>
                    <h2 className="text-lg font-semibold">Sets</h2>
                    <p className="mt-1 text-sm text-muted">
                      Logged sets will appear after session events are processed.
                    </p>
                  </div>
                  <span className="rounded-full border border-border px-3 py-1 text-xs font-medium text-muted">
                    0 sets
                  </span>
                </div>

                <div className="overflow-hidden rounded-2xl border border-border">
                  <div className="overflow-x-auto">
                    <table className="min-w-full border-collapse text-left text-sm">
                      <thead className="bg-black/10 text-muted-strong">
                        <tr>
                          <th className="px-4 py-3 font-medium">Exercise</th>
                          <th className="px-4 py-3 font-medium">Set</th>
                          <th className="px-4 py-3 font-medium">Weight</th>
                          <th className="px-4 py-3 font-medium">Target</th>
                          <th className="px-4 py-3 font-medium">Actual</th>
                          <th className="px-4 py-3 font-medium">Time</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr className="border-t border-border">
                          <td
                            colSpan={6}
                            className="px-4 py-6 text-center text-sm text-muted"
                          >
                            No sets yet.
                          </td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            </section>
          </div>
        </section>
      </div>
    </main>
  );
}
