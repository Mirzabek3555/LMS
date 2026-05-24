import Link from "next/link";

export default function Home() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center p-24 bg-background">
      <div className="z-10 max-w-5xl w-full items-center justify-between font-mono text-sm lg:flex">
        <div className="fixed bottom-0 left-0 flex h-48 w-full items-end justify-center bg-gradient-to-t from-background via-background lg:static lg:h-auto lg:w-auto lg:bg-none">
          <h1 className="text-4xl font-bold text-primary">EduPlatform</h1>
        </div>
      </div>

      <div className="relative flex place-items-center my-20 before:absolute before:h-[300px] before:w-full sm:before:w-[480px] before:-translate-x-1/2 before:rounded-full before:bg-gradient-radial before:from-primary/20 before:to-transparent before:blur-2xl before:content-[''] after:absolute after:-z-20 after:h-[180px] after:w-full sm:after:w-[240px] after:translate-x-1/3 after:bg-gradient-conic after:from-primary/40 after:via-primary/20 after:blur-2xl after:content-[''] z-[-1]">
        <h2 className="text-5xl md:text-7xl font-extrabold text-center max-w-4xl tracking-tight text-white drop-shadow-lg">
          The Future of <span className="text-transparent bg-clip-text bg-gradient-to-r from-primary to-purple-400">IT Education</span> is Here.
        </h2>
      </div>

      <div className="mb-32 grid text-center lg:max-w-5xl lg:w-full lg:mb-0 lg:grid-cols-3 gap-8">
        <Link
          href="/login"
          className="group rounded-xl border border-border/40 bg-card/50 backdrop-blur-sm px-5 py-8 transition-colors hover:border-primary/50 hover:bg-card"
        >
          <h2 className="mb-3 text-2xl font-semibold">
            Login{" "}
            <span className="inline-block transition-transform group-hover:translate-x-1 motion-reduce:transform-none text-primary">
              -&gt;
            </span>
          </h2>
          <p className="m-0 max-w-[30ch] text-sm opacity-70">
            Access your dashboard, manage lessons, and track progress.
          </p>
        </Link>

        <Link
          href="/register"
          className="group rounded-xl border border-border/40 bg-card/50 backdrop-blur-sm px-5 py-8 transition-colors hover:border-primary/50 hover:bg-card"
        >
          <h2 className="mb-3 text-2xl font-semibold">
            Apply{" "}
            <span className="inline-block transition-transform group-hover:translate-x-1 motion-reduce:transform-none text-primary">
              -&gt;
            </span>
          </h2>
          <p className="m-0 max-w-[30ch] text-sm opacity-70">
            Join as a new student and start your journey today.
          </p>
        </Link>

        <div
          className="group rounded-xl border border-border/40 bg-card/50 backdrop-blur-sm px-5 py-8 transition-colors hover:border-primary/50 hover:bg-card"
        >
          <h2 className="mb-3 text-2xl font-semibold">
            Learn More{" "}
            <span className="inline-block transition-transform group-hover:translate-x-1 motion-reduce:transform-none text-primary">
              -&gt;
            </span>
          </h2>
          <p className="m-0 max-w-[30ch] text-sm opacity-70">
            Explore our curriculum, AI features, and mentorship programs.
          </p>
        </div>
      </div>
    </main>
  );
}
