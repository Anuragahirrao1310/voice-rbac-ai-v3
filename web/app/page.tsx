import { VoiceCommand } from "@/components/voice-command";
import Link from "next/link";

export default function Home() {
  return (
    <main className="relative min-h-screen">
      <VoiceCommand />

      {/* Voice Enrollment */}
      <Link
        href="/enroll"
        className="group fixed right-6 top-6 z-50 flex items-center gap-2 rounded-full border border-white/10 bg-black/60 px-4 py-2 text-xs text-white/70 backdrop-blur-md transition-all duration-300 hover:border-cyan-400/30 hover:bg-cyan-400/[0.06] hover:text-cyan-300"
      >
        <span className="text-sm">◉</span>
        <span>Voice Enrollment</span>
      </Link>
    </main>
  );
}