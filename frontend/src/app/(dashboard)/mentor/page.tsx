import { Activity, Users, BookOpen, CheckCircle } from "lucide-react";

export default function MentorDashboard() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-foreground">Overview</h1>
        <p className="text-muted-foreground">Welcome back! Here's what's happening with your groups today.</p>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-border/40 bg-card p-6 shadow-sm">
          <div className="flex items-center gap-4">
            <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10">
              <Users className="h-6 w-6 text-primary" />
            </div>
            <div>
              <p className="text-sm font-medium text-muted-foreground">Total Students</p>
              <h2 className="text-3xl font-bold">142</h2>
            </div>
          </div>
        </div>

        <div className="rounded-xl border border-border/40 bg-card p-6 shadow-sm">
          <div className="flex items-center gap-4">
            <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-emerald-500/10">
              <BookOpen className="h-6 w-6 text-emerald-500" />
            </div>
            <div>
              <p className="text-sm font-medium text-muted-foreground">Active Groups</p>
              <h2 className="text-3xl font-bold">6</h2>
            </div>
          </div>
        </div>

        <div className="rounded-xl border border-border/40 bg-card p-6 shadow-sm">
          <div className="flex items-center gap-4">
            <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-blue-500/10">
              <CheckCircle className="h-6 w-6 text-blue-500" />
            </div>
            <div>
              <p className="text-sm font-medium text-muted-foreground">Avg. Attendance</p>
              <h2 className="text-3xl font-bold">94%</h2>
            </div>
          </div>
        </div>

        <div className="rounded-xl border border-border/40 bg-card p-6 shadow-sm">
          <div className="flex items-center gap-4">
            <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-orange-500/10">
              <Activity className="h-6 w-6 text-orange-500" />
            </div>
            <div>
              <p className="text-sm font-medium text-muted-foreground">Pending Homework</p>
              <h2 className="text-3xl font-bold">28</h2>
            </div>
          </div>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-7">
        <div className="rounded-xl border border-border/40 bg-card p-6 shadow-sm lg:col-span-4">
          <h3 className="mb-4 text-xl font-semibold tracking-tight">Today's Schedule</h3>
          <div className="space-y-4">
            <div className="flex items-center justify-between rounded-lg border border-border/50 p-4 transition-colors hover:bg-secondary/50">
              <div className="flex items-center gap-4">
                <div className="flex h-12 w-12 flex-col items-center justify-center rounded bg-primary/10 text-primary">
                  <span className="text-xs font-medium">14:00</span>
                </div>
                <div>
                  <h4 className="font-medium">Python Backend (Group 12)</h4>
                  <p className="text-sm text-muted-foreground">Topic: Django ORM Queries</p>
                </div>
              </div>
              <button className="rounded bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90">
                Start Lesson
              </button>
            </div>

            <div className="flex items-center justify-between rounded-lg border border-border/50 p-4 transition-colors hover:bg-secondary/50">
              <div className="flex items-center gap-4">
                <div className="flex h-12 w-12 flex-col items-center justify-center rounded bg-primary/10 text-primary">
                  <span className="text-xs font-medium">16:30</span>
                </div>
                <div>
                  <h4 className="font-medium">React Frontend (Group 08)</h4>
                  <p className="text-sm text-muted-foreground">Topic: State Management</p>
                </div>
              </div>
              <button className="rounded bg-secondary px-4 py-2 text-sm font-medium text-foreground hover:bg-secondary/80">
                Prepare
              </button>
            </div>
          </div>
        </div>

        <div className="rounded-xl border border-border/40 bg-card p-6 shadow-sm lg:col-span-3">
          <div className="flex items-center justify-between mb-4">
             <h3 className="text-xl font-semibold tracking-tight">AI Insights</h3>
             <span className="text-xs font-medium bg-primary/20 text-primary px-2 py-1 rounded">GPT-4o</span>
          </div>
          <div className="space-y-4">
             <div className="rounded border border-primary/20 bg-primary/5 p-4">
                <p className="text-sm text-foreground">
                  <span className="font-semibold text-primary">Attention needed:</span> Group 08 is struggling with Redux concepts. Consider spending 15 extra minutes on basic state flow diagrams today.
                </p>
             </div>
             <div className="rounded border border-border/50 bg-secondary/20 p-4">
                <p className="text-sm text-muted-foreground">
                  3 students in Python Backend are consistently late. Sending automated reminders could improve attendance.
                </p>
             </div>
          </div>
        </div>
      </div>
    </div>
  );
}
