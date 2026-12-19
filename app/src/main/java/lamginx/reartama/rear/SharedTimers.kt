package lamginx.reartama.rear

/**
 * `WebView.pauseTimers()` and `resumeTimers()` stop and start parsing and JavaScript timers for every
 * WebView of the process, not only the one they are called on. HyperOS can replace the rear window
 * with a second one in the same process, so the windows' wishes are counted here: timers pause when
 * the last window that wants the game running stops, and resume with the first that wants it again.
 */
class SharedTimers {
    private val runners = HashSet<Any>()
    private var paused = false

    /**
     * Records whether [owner] wants the game running. Returns `true` when the caller must resume the
     * process' timers, `false` when it must pause them, `null` when they are already right.
     */
    @Synchronized
    fun set(owner: Any, running: Boolean): Boolean? {
        if (running) runners.add(owner) else runners.remove(owner)
        val pause = runners.isEmpty()
        if (pause == paused) return null
        paused = pause
        return !pause
    }
}
