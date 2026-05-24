import Link from "next/link";
import { 
    LayoutDashboard, Users, BookOpen, Calendar, 
    MessageSquare, Settings, Award, Activity 
} from "lucide-react";

export function Sidebar() {
  return (
    <aside className="hidden border-r border-border/40 bg-card/50 backdrop-blur-md md:flex w-64 flex-col">
      <div className="flex h-16 items-center px-6 border-b border-border/40">
        <Link href="/" className="flex items-center gap-2 font-bold text-xl text-primary">
          <div className="h-6 w-6 rounded bg-primary/20 flex items-center justify-center">
             <span className="text-primary text-xs">EP</span>
          </div>
          EduPlatform
        </Link>
      </div>
      <nav className="flex-1 space-y-1 p-4 overflow-y-auto">
        <div className="mb-4">
            <p className="px-2 text-xs font-medium text-muted-foreground uppercase tracking-wider mb-2">Overview</p>
            <Link href="/dashboard" className="flex items-center gap-3 rounded-lg bg-primary/10 px-3 py-2 text-primary transition-all hover:bg-primary/20">
            <LayoutDashboard className="h-5 w-5" />
            Dashboard
            </Link>
            <Link href="/groups" className="flex items-center gap-3 rounded-lg px-3 py-2 text-muted-foreground transition-all hover:bg-secondary hover:text-foreground">
            <Users className="h-5 w-5" />
            My Groups
            </Link>
            <Link href="/lessons" className="flex items-center gap-3 rounded-lg px-3 py-2 text-muted-foreground transition-all hover:bg-secondary hover:text-foreground">
            <BookOpen className="h-5 w-5" />
            Lessons & Materials
            </Link>
            <Link href="/attendance" className="flex items-center gap-3 rounded-lg px-3 py-2 text-muted-foreground transition-all hover:bg-secondary hover:text-foreground">
            <Calendar className="h-5 w-5" />
            Attendance
            </Link>
        </div>

        <div className="mb-4">
            <p className="px-2 text-xs font-medium text-muted-foreground uppercase tracking-wider mb-2">Tools</p>
            <Link href="/chat" className="flex items-center gap-3 rounded-lg px-3 py-2 text-muted-foreground transition-all hover:bg-secondary hover:text-foreground">
            <MessageSquare className="h-5 w-5" />
            Messages
            </Link>
            <Link href="/ai-assistant" className="flex items-center gap-3 rounded-lg px-3 py-2 text-muted-foreground transition-all hover:bg-secondary hover:text-foreground">
            <Activity className="h-5 w-5" />
            AI Assistant
            </Link>
            <Link href="/gamification" className="flex items-center gap-3 rounded-lg px-3 py-2 text-muted-foreground transition-all hover:bg-secondary hover:text-foreground">
            <Award className="h-5 w-5" />
            Leaderboard
            </Link>
        </div>
      </nav>
      <div className="p-4 border-t border-border/40">
         <Link href="/settings" className="flex items-center gap-3 rounded-lg px-3 py-2 text-muted-foreground transition-all hover:bg-secondary hover:text-foreground">
          <Settings className="h-5 w-5" />
          Settings
        </Link>
      </div>
    </aside>
  );
}
