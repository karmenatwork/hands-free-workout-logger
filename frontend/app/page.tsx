import SessionSetup from "@/components/session-setup";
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
            <SessionSetup />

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
