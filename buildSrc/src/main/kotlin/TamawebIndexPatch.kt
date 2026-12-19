object TamawebIndexPatch {
    /** Scripts from web/phone injected after src/Main.js, in order; i18n.js early so the rest can ask the language; phone-world.js stays last. */
    val PHONE_SCRIPTS = listOf("no-telemetry.js", "i18n.js", "geometry.js", "backdrop.js", "backup.js", "state.js", "world-model.js", "camera-tap.js", "room.js", "notices.js", "notice-machine.js", "notice-world.js", "text-entry.js", "sleep-tap.js", "idle-fps.js", "phone-world.js")

    private val DOT_ALL = setOf(RegexOption.DOT_MATCHES_ALL)

    private val trackerBlocks = listOf(
        "Google tag" to Regex("""[ \t]*<!-- Google tag[^>]*-->(?:\s*<script[^>]*>.*?</script>)+[ \t]*\n?""", DOT_ALL),
        "Sentry" to Regex("""[ \t]*<!-- Sentry -->(?:\s*<script[^>]*>.*?</script>)+[ \t]*\n?""", DOT_ALL),
        "RudderStack" to Regex("""[ \t]*<!-- RudderStack -->(?:\s*<script[^>]*>.*?</script>)+[ \t]*\n?""", DOT_ALL),
    )

    private val manifestLink = Regex("""[ \t]*<link rel="manifest"[^>]*>[ \t]*\n?""")
    private val iconLinks = Regex("""[ \t]*<link rel="(?:apple-touch-icon|icon)"[^>]*>[ \t]*\n?""")

    private val firstResourceScript = Regex("""[ \t]*<script[^>]*\ssrc="resources/""")
    private val stylesLink = Regex("""<link rel="stylesheet" href="styles\.css">[ \t]*\n?""")
    private val mainScript = Regex("""<script src="src/Main\.js"></script>[ \t]*\n?""")

    fun patch(html: String): String {
        var out = html
        for ((name, regex) in trackerBlocks) {
            check(regex.containsMatchIn(out)) { "Tamaweb index.html drift: '$name' block not found" }
            out = regex.replaceFirst(out, "")
        }
        check(manifestLink.containsMatchIn(out)) { "Tamaweb index.html drift: manifest link not found" }
        out = manifestLink.replace(out, "")
        out = iconLinks.replace(out, "")

        val resource = checkNotNull(firstResourceScript.find(out)) {
            "Tamaweb index.html drift: first resources/ script not found"
        }
        out = out.substring(0, resource.range.first) +
            "    <script src=\"../phone/boot.js\"></script>\n" + out.substring(resource.range.first)

        val styles = checkNotNull(stylesLink.find(out)) { "Tamaweb index.html drift: styles.css link not found" }
        val cssEnd = styles.range.last + 1
        out = out.substring(0, cssEnd) +
            "    <link rel=\"stylesheet\" href=\"../phone/rear.css\">\n" + out.substring(cssEnd)

        val main = checkNotNull(mainScript.find(out)) { "Tamaweb index.html drift: src/Main.js script not found" }
        val mainEnd = main.range.last + 1
        val injected = PHONE_SCRIPTS.joinToString("") { "    <script src=\"../phone/$it\"></script>\n" }
        return out.substring(0, mainEnd) + injected + out.substring(mainEnd)
    }
}
