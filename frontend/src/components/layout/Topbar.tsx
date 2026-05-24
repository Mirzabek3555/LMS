import { Bell, Search, User } from "lucide-react";

export function Topbar() {
  return (
    <header className="flex h-16 items-center gap-4 border-b border-border/40 bg-card/50 backdrop-blur-md px-6">
      <div className="flex flex-1 items-center gap-4">
        <form className="relative flex-1 md:max-w-sm">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
          <input
            type="search"
            placeholder="Search groups, students, lessons..."
            className="w-full rounded-md border border-border bg-background px-9 py-2 text-sm text-foreground shadow-sm transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
          />
        </form>
      </div>
      <div className="flex items-center gap-4">
        <button className="relative rounded-full p-2 text-muted-foreground hover:bg-secondary hover:text-foreground">
          <Bell className="h-5 w-5" />
          <span className="absolute top-1.5 right-1.5 flex h-2 w-2 rounded-full bg-primary"></span>
        </button>
        <button className="flex h-9 w-9 items-center justify-center rounded-full border border-border bg-secondary overflow-hidden">
          <User className="h-5 w-5 text-muted-foreground" />
        </button>
      </div>
    </header>
  );
}
