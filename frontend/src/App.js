import { useMemo, useState } from 'react'
import { ArrowRight, ChevronDown, Download, Edit3, Layers3, Menu, Sparkles } from 'lucide-react'

const recent = [
  { name: 'Launch Reel', meta: 'MP4 · EN · Neon', time: '2m ago' },
  { name: 'Podcast Cutdown', meta: 'MOV · TE · Podcast', time: '1h ago' },
  { name: 'Brand Demo', meta: 'SRT · VTT · Corporate', time: 'Today' },
]

const exportsList = ['MP4', 'MOV', 'SRT', 'VTT', 'ASS', 'TXT', 'JSON']

const stylePresets = [
  'Classic', 'Studio', 'Creator', 'Neon', 'Minimal', 'Cinematic', 'Karaoke',
]

const inAnimations = [
  'Fade In', 'Pop In', 'Rise Up', 'Slide Left', 'Slide Right', 'Zoom In', 'Blur In', 'Typewriter',
]

const outAnimations = [
  'Fade Out', 'Drop', 'Slide Left', 'Slide Right', 'Zoom Out', 'Blur Out', 'None',
]

const settings = [
  'Language', 'Caption Style', 'Font', 'Font Size', 'Font Weight', 'Letter Spacing',
  'Line Height', 'Text Color', 'Background Color', 'Outline', 'Shadow', 'Position',
  'In Animation', 'Out Animation', 'Transition', 'Word Highlight', 'Speaker Colors',
]

export default function App() {
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [query, setQuery] = useState('')

  const filteredRecent = useMemo(
    () => recent.filter((item) => item.name.toLowerCase().includes(query.toLowerCase())),
    [query],
  )

  return (
    <div className="min-h-screen bg-[#07111f] text-slate-50">
      <header className="sticky top-0 z-50 border-b border-white/10 bg-slate-950/70 backdrop-blur-xl">
        <div className="mx-auto flex max-w-[1600px] items-center justify-between px-4 py-4 md:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-violet-500 to-cyan-400 shadow-glass">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <div className="text-sm font-semibold tracking-[0.24em] uppercase text-slate-300">Video Caption Studio</div>
              <div className="text-xs text-slate-400">Frontend client · premium caption editor</div>
            </div>
          </div>
          <nav className="hidden items-center gap-4 md:flex">
            <a className="text-sm text-slate-300 transition hover:text-white" href="#workspace">Workspace</a>
            <a className="text-sm text-slate-300 transition hover:text-white" href="#exports">Exports</a>
            <a className="text-sm text-slate-300 transition hover:text-white" href="#projects">Projects</a>
          </nav>
          <button
            className="rounded-full border border-white/10 bg-white/5 px-4 py-2 text-sm backdrop-blur-md md:hidden"
            onClick={() => setSidebarOpen((v) => !v)}
          >
            <Menu className="mr-2 inline-block h-4 w-4" /> Menu
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-[1600px] px-4 pb-28 pt-8 md:px-6 lg:px-8">
        <section className="mb-10 overflow-hidden rounded-[32px] border border-white/10 bg-white/[0.04] p-6 shadow-glass backdrop-blur-xl md:p-10">
          <div className="grid gap-8 lg:grid-cols-[1.2fr_.8fr] lg:items-center">
            <div>
              <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-cyan-400/20 bg-cyan-400/10 px-4 py-2 text-xs font-semibold uppercase tracking-[0.28em] text-cyan-100">
                Premium caption workflow
              </div>
              <h1 className="max-w-4xl text-4xl font-semibold tracking-tight text-white md:text-6xl">
                Build cinematic captions with a studio-grade SaaS experience.
              </h1>
              <p className="mt-5 max-w-2xl text-base leading-8 text-slate-300 md:text-lg">
                React frontend and FastAPI backend, now separated more clearly for production workflows.
                Choose premium styles, independent in/out animations, and export polished caption packs.
              </p>
              <div className="mt-8 flex flex-wrap gap-3">
                <button className="rounded-full bg-gradient-to-r from-violet-500 to-cyan-400 px-6 py-3 text-sm font-semibold text-white shadow-glass">
                  Upload video <ArrowRight className="ml-2 inline-block h-4 w-4" />
                </button>
                <button className="rounded-full border border-white/10 bg-white/5 px-6 py-3 text-sm font-semibold text-white backdrop-blur-md">
                  View demo
                </button>
              </div>
            </div>

            <div className="rounded-[28px] border border-white/10 bg-slate-950/60 p-4">
              <div className="rounded-[22px] border border-white/10 bg-[radial-gradient(circle_at_top,_rgba(124,108,255,.22),_transparent_40%),linear-gradient(180deg,rgba(15,23,42,.92),rgba(8,15,28,.96))] p-5">
                <div className="mb-4 flex items-center justify-between text-xs uppercase tracking-[0.24em] text-slate-400">
                  <span>Live Preview</span>
                  <span className="rounded-full border border-white/10 bg-white/5 px-3 py-1">Pro</span>
                </div>
                <div className="rounded-[20px] border border-white/10 bg-black/30 p-6">
                  <div className="text-sm text-slate-400">Speaker 1</div>
                  <div className="mt-3 max-w-md text-2xl font-semibold leading-snug text-white">
                    Separate in and out animations make captions feel much more polished.
                  </div>
                  <div className="mt-6 flex flex-wrap gap-2 text-xs text-slate-300">
                    <span className="rounded-full border border-cyan-400/20 bg-cyan-400/10 px-3 py-1">Fade In</span>
                    <span className="rounded-full border border-violet-400/20 bg-violet-400/10 px-3 py-1">Rise Out</span>
                    <span className="rounded-full border border-white/10 bg-white/5 px-3 py-1">Inter</span>
                    <span className="rounded-full border border-white/10 bg-white/5 px-3 py-1">Large</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section id="workspace" className="grid gap-6 xl:grid-cols-[1.25fr_.75fr]">
          <div className="space-y-6">
            <div className="rounded-[28px] border border-white/10 bg-white/[0.04] p-5 shadow-glass backdrop-blur-xl md:p-6">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="text-lg font-semibold">Video Preview</h2>
                <div className="flex items-center gap-2 text-sm text-slate-400">
                  <Layers3 className="h-4 w-4" /> Timeline ready
                </div>
              </div>
              <div className="aspect-video rounded-[24px] border border-white/10 bg-[linear-gradient(135deg,rgba(10,16,28,.95),rgba(24,35,58,.95)),radial-gradient(circle_at_20%_20%,rgba(124,108,255,.3),transparent_28%),radial-gradient(circle_at_80%_80%,rgba(41,215,255,.16),transparent_30%)] p-5">
                <div className="flex h-full flex-col justify-between rounded-[18px] border border-white/10 bg-black/20 p-5">
                  <div className="flex items-center justify-between text-xs uppercase tracking-[0.24em] text-slate-400">
                    <span>4K Preview</span>
                    <span>00:42 / 02:18</span>
                  </div>
                  <div className="mx-auto max-w-2xl rounded-2xl border border-white/10 bg-black/40 px-6 py-4 text-center text-2xl font-semibold text-white shadow-glass">
                    Premium captions should feel invisible until you need them.
                  </div>
                </div>
              </div>
            </div>

            <div className="rounded-[28px] border border-white/10 bg-white/[0.04] p-5 shadow-glass backdrop-blur-xl md:p-6">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="text-lg font-semibold">Timeline Editor</h2>
                <button className="rounded-full border border-white/10 bg-white/5 px-3 py-2 text-sm">Undo / Redo</button>
              </div>
              <div className="space-y-3">
                {[0, 1, 2, 3].map((row) => (
                  <div key={row} className="h-14 rounded-2xl border border-white/10 bg-white/5" />
                ))}
              </div>
            </div>
          </div>

          <aside className={`${sidebarOpen ? '' : 'hidden xl:block'} space-y-6`}>
            <div className="rounded-[28px] border border-white/10 bg-white/[0.04] p-5 shadow-glass backdrop-blur-xl md:p-6">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="text-lg font-semibold">Caption Studio</h2>
                <ChevronDown className="h-4 w-4 text-slate-400" />
              </div>
              <div className="space-y-3">
                {settings.map((item) => (
                  <div key={item} className="flex items-center justify-between rounded-2xl border border-white/10 bg-slate-950/50 px-4 py-3">
                    <span className="text-sm text-slate-200">{item}</span>
                    <span className="text-xs text-slate-400">Edit</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-[28px] border border-white/10 bg-white/[0.04] p-5 shadow-glass backdrop-blur-xl md:p-6">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="text-lg font-semibold">Caption Styles</h2>
                <span className="text-xs text-slate-400">{stylePresets.length} presets</span>
              </div>
              <div className="grid grid-cols-2 gap-3">
                {stylePresets.map((item) => (
                  <button key={item} className="rounded-2xl border border-white/10 bg-slate-950/50 px-4 py-3 text-sm">
                    {item}
                  </button>
                ))}
              </div>
            </div>

            <div className="rounded-[28px] border border-white/10 bg-white/[0.04] p-5 shadow-glass backdrop-blur-xl md:p-6">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="text-lg font-semibold">In Animations</h2>
                <span className="text-xs text-slate-400">{inAnimations.length} choices</span>
              </div>
              <div className="grid grid-cols-2 gap-3">
                {inAnimations.map((item) => (
                  <button key={item} className="rounded-2xl border border-white/10 bg-slate-950/50 px-4 py-3 text-sm">
                    {item}
                  </button>
                ))}
              </div>
            </div>

            <div className="rounded-[28px] border border-white/10 bg-white/[0.04] p-5 shadow-glass backdrop-blur-xl md:p-6">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="text-lg font-semibold">Out Animations</h2>
                <span className="text-xs text-slate-400">{outAnimations.length} choices</span>
              </div>
              <div className="grid grid-cols-2 gap-3">
                {outAnimations.map((item) => (
                  <button key={item} className="rounded-2xl border border-white/10 bg-slate-950/50 px-4 py-3 text-sm">
                    {item}
                  </button>
                ))}
              </div>
            </div>

            <div id="exports" className="rounded-[28px] border border-white/10 bg-white/[0.04] p-5 shadow-glass backdrop-blur-xl md:p-6">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="text-lg font-semibold">Export</h2>
                <Download className="h-4 w-4 text-slate-400" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                {exportsList.map((item) => (
                  <button key={item} className="rounded-2xl border border-white/10 bg-slate-950/50 px-4 py-3 text-sm">
                    {item}
                  </button>
                ))}
              </div>
            </div>
          </aside>
        </section>

        <section className="mt-6 grid gap-6 xl:grid-cols-[1.1fr_.9fr]">
          <div className="rounded-[28px] border border-white/10 bg-white/[0.04] p-5 shadow-glass backdrop-blur-xl md:p-6">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold">Editable Transcript</h2>
              <div className="flex items-center gap-2 text-sm text-slate-400">
                <Edit3 className="h-4 w-4" /> Live editing
              </div>
            </div>
            <div className="mt-4 space-y-3">
              {[0, 1, 2, 3, 4].map((row) => (
                <div key={row} className="rounded-2xl border border-white/10 bg-slate-950/40 p-4">
                  <div className="mb-2 text-xs uppercase tracking-[0.22em] text-slate-500">00:0{row} · Speaker {row % 2 ? 2 : 1}</div>
                  <div className="rounded-xl border border-white/10 bg-black/20 p-3 text-sm text-slate-200">
                    This is a premium transcript row ready for inline editing and AI correction.
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div id="projects" className="rounded-[28px] border border-white/10 bg-white/[0.04] p-5 shadow-glass backdrop-blur-xl md:p-6">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-lg font-semibold">Recent Projects</h2>
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search"
                className="rounded-full border border-white/10 bg-slate-950/50 px-4 py-2 text-sm outline-none"
              />
            </div>
            <div className="space-y-3">
              {filteredRecent.map((item) => (
                <div key={item.name} className="rounded-2xl border border-white/10 bg-slate-950/50 p-4">
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <div className="font-medium text-white">{item.name}</div>
                      <div className="mt-1 text-sm text-slate-400">{item.meta}</div>
                    </div>
                    <div className="text-xs text-slate-500">{item.time}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="mt-6 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          {[
            ['Glassmorphism UI', 'Modern visual depth with layered panels and soft lighting.'],
            ['Accessible by default', 'Keyboard-friendly, readable, and tuned for WCAG AA patterns.'],
            ['Fast editing', 'Virtualized transcript list and motion-aware interactions.'],
            ['Creator exports', 'Tailored outputs for Shorts, Reels, YouTube, and more.'],
          ].map(([title, body]) => (
            <div key={title} className="rounded-[24px] border border-white/10 bg-white/[0.04] p-5">
              <div className="mb-2 text-sm font-semibold text-white">{title}</div>
              <div className="text-sm leading-7 text-slate-400">{body}</div>
            </div>
          ))}
        </section>

        <footer className="mt-10 border-t border-white/10 py-8 text-sm text-slate-500">
          Frontend and backend are now clearly separated, with the UI consuming the API rather than blending server templates into the same client.
        </footer>
      </main>

      <div className="fixed inset-x-0 bottom-0 z-40 border-t border-white/10 bg-slate-950/85 p-3 backdrop-blur-xl xl:hidden">
        <div className="mx-auto flex max-w-[1600px] items-center gap-3">
          <button className="flex-1 rounded-2xl bg-gradient-to-r from-violet-500 to-cyan-400 px-4 py-3 text-sm font-semibold text-white">Export</button>
          <button className="flex-1 rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-sm font-semibold text-white">Save</button>
        </div>
      </div>
    </div>
  )
}
