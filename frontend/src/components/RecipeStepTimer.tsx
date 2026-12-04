import { useEffect, useState } from 'react'
import { Pause, Play, RotateCcw, Timer } from 'lucide-react'

export function RecipeStepTimer({ minutes }: { minutes: number }) {
  const initialSeconds = Math.max(1, Math.round(minutes * 60))
  const [secondsLeft, setSecondsLeft] = useState(initialSeconds)
  const [running, setRunning] = useState(false)

  useEffect(() => {
    setSecondsLeft(initialSeconds)
    setRunning(false)
  }, [initialSeconds])

  useEffect(() => {
    if (!running) return
    const id = window.setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          setRunning(false)
          return 0
        }
        return prev - 1
      })
    }, 1000)
    return () => window.clearInterval(id)
  }, [running])

  const mins = String(Math.floor(secondsLeft / 60)).padStart(2, '0')
  const secs = String(secondsLeft % 60).padStart(2, '0')

  return (
    <div className="mt-1.5 inline-flex items-center gap-2 px-2.5 py-1 rounded-lg bg-[var(--bg-surface)] border border-[var(--border-subtle)] text-[11px]">
      <Timer className="w-3.5 h-3.5 text-[var(--accent-terracotta)]" />
      <span className="font-mono font-semibold tabular-nums">
        {secondsLeft === 0 ? 'Done!' : `${mins}:${secs}`}
      </span>
      <button
        type="button"
        onClick={() => setRunning((r) => !r)}
        disabled={secondsLeft === 0}
        className="p-0.5 rounded hover:bg-[var(--bg-subtle)] disabled:opacity-40"
        aria-label={running ? 'Pause step timer' : 'Start step timer'}
      >
        {running ? <Pause className="w-3 h-3" /> : <Play className="w-3 h-3" />}
      </button>
      <button
        type="button"
        onClick={() => {
          setRunning(false)
          setSecondsLeft(initialSeconds)
        }}
        className="p-0.5 rounded hover:bg-[var(--bg-subtle)]"
        aria-label="Reset step timer"
      >
        <RotateCcw className="w-3 h-3" />
      </button>
    </div>
  )
}
