import java.io.File
import org.junit.Assert.assertTrue
import org.junit.Test

class TamawebIndexPatchTest {
    private val input = File(System.getProperty("tamaweb.index")).readText()
    private val output by lazy { TamawebIndexPatch.patch(input) }

    @Test
    fun `strips trackers`() {
        listOf("googletagmanager", "sentry-cdn", "Sentry.init", "rudderanalytics.load", "manifest.webmanifest")
            .forEach { assertTrue("still contains $it", !output.contains(it)) }
    }

    @Test
    fun `injects our layer in order`() {
        val boot = output.indexOf("<script src=\"../phone/boot.js\">")
        assertTrue(boot >= 0)
        assertTrue(boot < output.indexOf("<script src=\"resources/"))
        val styles = output.indexOf("href=\"styles.css\"")
        val rear = output.indexOf("<link rel=\"stylesheet\" href=\"../phone/rear.css\">")
        assertTrue(styles in 0 until rear)
        var last = output.indexOf("<script src=\"src/Main.js\">")
        assertTrue(last >= 0)
        for (name in TamawebIndexPatch.PHONE_SCRIPTS) {
            val at = output.indexOf("<script src=\"../phone/$name\">")
            assertTrue("$name missing or out of order", at > last)
            last = at
        }
        assertTrue(TamawebIndexPatch.PHONE_SCRIPTS.last() == "phone-world.js")
        assertTrue(TamawebIndexPatch.PHONE_SCRIPTS[1] == "i18n.js")
    }

    @Test(expected = IllegalStateException::class)
    fun `fails loudly on drift`() {
        TamawebIndexPatch.patch("<html></html>")
    }

    @Test
    fun `keeps the game`() {
        val scripts = Regex("<script[^>]*src=\"(src/[^\"]+)\"").findAll(input).map { it.groupValues[1] }.toList()
        assertTrue(scripts.isNotEmpty())
        scripts.forEach { assertTrue("lost $it", output.contains("src=\"$it\"")) }
    }

    @Test
    fun `has no off-device urls in src or href`() {
        val external = Regex("""\b(?:src|href)\s*=\s*["']\s*(?:https?:)?//""", RegexOption.IGNORE_CASE)
            .findAll(output).map { it.value }.toList()
        assertTrue("off-device urls: $external", external.isEmpty())
    }

    @Test
    fun `phone scripts are the expected list`() {
        assertTrue(TamawebIndexPatch.PHONE_SCRIPTS == listOf("no-telemetry.js", "i18n.js", "geometry.js", "backdrop.js", "backup.js", "state.js", "world-model.js", "camera-tap.js", "room.js", "notices.js", "notice-machine.js", "notice-world.js", "text-entry.js", "sleep-tap.js", "idle-fps.js", "phone-world.js"))
    }

    @Test
    fun `telemetry override runs first after Main`() {
        assertTrue(TamawebIndexPatch.PHONE_SCRIPTS.first() == "no-telemetry.js")
    }
}
