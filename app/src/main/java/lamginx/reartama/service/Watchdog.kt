package lamginx.reartama.service

/**
 * Pure decision logic for the respawn watchdog: what [PetService] should do with an
 * (alive?, dozing?) reading of the pet's window. It never touches Android, so the guards
 * are unit tested directly.
 *
 * The tick cadence itself is the backoff (a dead window is retried every tick, never faster);
 * [Decision.isNewState] lets the caller log only on a transition instead of once per attempt.
 */
object Watchdog {

    enum class State { ALIVE, DEAD, DOZING, UNKNOWN }

    data class Decision(val state: State, val isNewState: Boolean) {
        /** Only a confirmed-dead window that is not dozing, never an unknown one. */
        val shouldRespawn: Boolean get() = state == State.DEAD
    }

    /**
     * [alive] null means this process is not bound to the shell yet, so nothing can be asked.
     * That is the normal state of every new app process; treating it as dead re-placed (and so
     * lit) a window that was very likely fine. It is asked again the moment the bridge connects.
     *
     * [dozing] wins over everything: the window let its display go dark on purpose, and
     * re-placing it would wake the display and undo the sleep.
     */
    fun decide(previous: State?, alive: Boolean?, dozing: Boolean): Decision {
        val state = when {
            dozing -> State.DOZING
            alive == null -> State.UNKNOWN
            alive -> State.ALIVE
            else -> State.DEAD
        }
        return Decision(state, isNewState = state != previous)
    }
}
