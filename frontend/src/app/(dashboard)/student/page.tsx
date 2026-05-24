import { Award, BookOpen, CheckCircle, TrendingUp, Zap } from "lucide-react";

export default function StudentDashboard() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-foreground">My Learning Hub</h1>
        <p className="text-muted-foreground">Track your progress, complete tasks, and level up your skills.</p>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-border/40 bg-gradient-to-br from-primary/20 to-card p-6 shadow-sm relative overflow-hidden">
          <div className="relative z-10 flex flex-col justify-between h-full">
            <div className="flex items-center justify-between">
              <p className="text-sm font-medium text-foreground">Current Level</p>
              <Award className="h-5 w-5 text-primary" />
            </div>
            <div className="mt-4">
              <h2 className="text-3xl font-bold text-primary">Junior</h2>
              <p className="text-xs text-muted-foreground mt-1">2400 XP / 3000 XP to Next Rank</p>
              <div className="h-2 w-full bg-secondary rounded-full mt-2 overflow-hidden">
                 <div className="h-full bg-primary rounded-full w-[80%]"></div>
              </div>
            </div>
          </div>
        </div>

        <div className="rounded-xl border border-border/40 bg-card p-6 shadow-sm">
          <div className="flex items-center gap-4">
            <div className="flex h-12 w-12 items-center justify-center rounded-full bg-emerald-500/10">
              <CheckCircle className="h-6 w-6 text-emerald-500" />
            </div>
            <div>
              <p className="text-sm font-medium text-muted-foreground">Tasks Completed</p>
              <h2 className="text-3xl font-bold">42</h2>
            </div>
          </div>
        </div>

        <div className="rounded-xl border border-border/40 bg-card p-6 shadow-sm">
          <div className="flex items-center gap-4">
            <div className="flex h-12 w-12 items-center justify-center rounded-full bg-blue-500/10">
              <TrendingUp className="h-6 w-6 text-blue-500" />
            </div>
            <div>
              <p className="text-sm font-medium text-muted-foreground">Avg. Score</p>
              <h2 className="text-3xl font-bold">92%</h2>
            </div>
          </div>
        </div>

        <div className="rounded-xl border border-border/40 bg-card p-6 shadow-sm">
          <div className="flex items-center gap-4">
            <div className="flex h-12 w-12 items-center justify-center rounded-full bg-orange-500/10">
              <Zap className="h-6 w-6 text-orange-500" />
            </div>
            <div>
              <p className="text-sm font-medium text-muted-foreground">Streak</p>
              <h2 className="text-3xl font-bold">14 Days</h2>
            </div>
          </div>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-7">
        <div className="rounded-xl border border-border/40 bg-card p-6 shadow-sm lg:col-span-4">
          <div className="flex items-center justify-between mb-4">
             <h3 className="text-xl font-semibold tracking-tight">Active Courses</h3>
          </div>
          <div className="space-y-4">
            <div className="group relative overflow-hidden rounded-xl border border-border/50 bg-secondary/30 p-5 transition-all hover:bg-secondary/60">
              <div className="flex justify-between items-start mb-4">
                <div>
                   <h4 className="text-lg font-bold text-foreground">Full-Stack Python & React</h4>
                   <p className="text-sm text-muted-foreground">Module 4: Django REST Framework</p>
                </div>
                <span className="bg-primary/20 text-primary text-xs px-2 py-1 rounded font-medium">In Progress</span>
              </div>
              <div className="flex items-center justify-between mt-4 text-sm">
                 <span className="text-muted-foreground">Progress</span>
                 <span className="font-medium">65%</span>
              </div>
              <div className="h-1.5 w-full bg-background rounded-full mt-2 overflow-hidden">
                 <div className="h-full bg-primary rounded-full w-[65%]"></div>
              </div>
              <button className="mt-5 w-full rounded bg-primary py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90 transition-colors">
                Continue Learning
              </button>
            </div>
          </div>
        </div>

        <div className="rounded-xl border border-border/40 bg-card p-6 shadow-sm lg:col-span-3">
          <h3 className="mb-4 text-xl font-semibold tracking-tight">Upcoming Deadlines</h3>
          <div className="space-y-4">
            <div className="flex items-start gap-3 rounded-lg border border-orange-500/30 bg-orange-500/5 p-3">
               <div className="bg-orange-500/20 text-orange-500 p-2 rounded">
                 <BookOpen className="h-4 w-4" />
               </div>
               <div>
                  <h4 className="font-medium text-sm">API Authentication Task</h4>
                  <p className="text-xs text-muted-foreground mt-0.5">Due today at 23:59</p>
               </div>
            </div>
            <div className="flex items-start gap-3 rounded-lg border border-border/50 bg-secondary/30 p-3">
               <div className="bg-primary/20 text-primary p-2 rounded">
                 <BookOpen className="h-4 w-4" />
               </div>
               <div>
                  <h4 className="font-medium text-sm">React Final Project</h4>
                  <p className="text-xs text-muted-foreground mt-0.5">Due Friday at 18:00</p>
               </div>
            </div>
          </div>
          
          <div className="mt-6 rounded border border-primary/20 bg-primary/5 p-4 flex items-center justify-between">
              <div>
                  <h4 className="text-sm font-semibold text-primary">Need help?</h4>
                  <p className="text-xs text-muted-foreground mt-1">Ask the AI Assistant to explain concepts.</p>
              </div>
              <button className="bg-primary/20 hover:bg-primary/30 text-primary p-2 rounded-full transition-colors">
                  <Zap className="h-4 w-4" />
              </button>
          </div>
        </div>
      </div>
    </div>
  );
}
