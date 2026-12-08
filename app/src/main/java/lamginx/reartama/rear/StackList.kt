package lamginx.reartama.rear

/**
 * Parses `am stack list`. Verified present and in this format on Android 16 / HyperOS V816.
 * Task EXISTENCE is what this answers; where a task is composited is SurfaceDump's.
 */
object StackList {
    private val TASK_ID = Regex("""taskId=(\d+)""")
    private val DISPLAY = Regex("""\bdisplay=(\d+)""")
    private val DISPLAY_ID = Regex("""\bdisplayId=(\d+)""")
    private val TASK = Regex("""taskId=(\d+): ([^/\s]+)/\S+(?:.*?topActivity=ComponentInfo\{([^}]+)\})?""")
    private val TASK_OF = Regex("""taskId=(\d+): ([^/\s]+)/""")

    /** One task line with the display of the root task it sits under, in dump order (top first). */
    data class Entry(val task: Int, val pkg: String, val display: Int, val top: String)

    fun entries(output: String): List<Entry> {
        val out = mutableListOf<Entry>()
        var display = -1
        // A root task's own `displayId=` over its configuration's `display=`, where it has one:
        // only the first is the platform's.
        var rootSaid = false
        for (line in output.lineSequence()) {
            val t = TASK.find(line)
            if (t != null) {
                out += Entry(t.groupValues[1].toInt(), t.groupValues[2], display, t.groupValues[3])
                continue
            }
            val root = DISPLAY_ID.find(line)
            if (root != null) { display = root.groupValues[1].toInt(); rootSaid = true; continue }
            if (!rootSaid) DISPLAY.find(line)?.let { display = it.groupValues[1].toInt() }
        }
        return out
    }

    /**
     * The task of [pkg]'s [activitySuffix], or -1. [pkg]'s and nobody else's: the release and
     * the dev build share the activity's class, and matching its name alone took the other
     * build's panel for ours (see [OwnPanel]).
     */
    fun parseTaskId(output: String, pkg: String, activitySuffix: String): Int {
        for (line in output.lineSequence()) {
            if (!OwnPanel.names(line, pkg, activitySuffix)) continue
            val id = TASK_ID.find(line)?.groupValues?.getOrNull(1)?.toIntOrNull()
            if (id != null) return id
        }
        return -1
    }

    /** The display [task] is on, or null when it is not listed. */
    fun displayOf(output: String, task: Int): Int? = entries(output).firstOrNull { it.task == task }?.display

    /**
     * Whether the top task of [displayId] is the OTHER build's panel (another lamginx.reartama*
     * package than [ours], its RearActivity on top). The rear is that install's then, and this one
     * stands down. Read from the task order, so it holds on a dark rear too.
     */
    fun otherBuildOnTop(output: String, ours: String, displayId: Int): Boolean {
        val top = entries(output).firstOrNull { it.display == displayId } ?: return false
        return OwnPanel.isOtherBuild(top.pkg, ours) &&
            (top.top.isEmpty() || OwnPanel.names(top.top, top.pkg))
    }

    /**
     * Every task of [pkg], in dump order. The camera opened on the back has two — the rear
     * Camera and its front-screen companion, MainScreenSelfieActivity — and closing it means both.
     */
    fun taskIdsOf(output: String, pkg: String): List<Int> =
        TASK_OF.findAll(output).filter { it.groupValues[2] == pkg }.map { it.groupValues[1].toInt() }.toList()
}
