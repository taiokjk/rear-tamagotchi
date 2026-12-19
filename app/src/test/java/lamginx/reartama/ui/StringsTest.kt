package lamginx.reartama.ui

import android.content.Context
import android.content.res.Configuration
import androidx.test.core.app.ApplicationProvider
import java.util.Locale
import lamginx.reartama.R
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

/** Every text of the front screen exists in both languages, with the same arguments. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class StringsTest {
    private val base get() = ApplicationProvider.getApplicationContext<android.app.Application>()

    private fun inLanguage(tag: String): Context =
        base.createConfigurationContext(Configuration(base.resources.configuration).apply { setLocale(Locale.forLanguageTag(tag)) })

    private val ids: List<Pair<String, Int>> =
        R.string::class.java.fields.map { it.name to it.getInt(null) }.sortedBy { it.first }

    /** Names, a brand and the two language names: the same in both on purpose. */
    private val same = setOf("header_title", "language_english", "language_vietnamese")

    @Test fun `every text is translated`() {
        val en = inLanguage("en")
        val vi = inLanguage("vi")
        assertTrue(ids.size > 40)
        val untranslated = ids.filter { (name, id) -> name !in same && en.getString(id) == vi.getString(id) }.map { it.first }
        assertEquals(emptyList<String>(), untranslated)
    }

    @Test fun `the two languages take the same arguments`() {
        val en = inLanguage("en")
        val vi = inLanguage("vi")
        val spec = Regex("""%\d+\$[ds]""")
        val different = ids.filter { (_, id) ->
            spec.findAll(en.getString(id)).map { it.value }.sorted().toList() != spec.findAll(vi.getString(id)).map { it.value }.sorted().toList()
        }.map { it.first }
        assertEquals(emptyList<String>(), different)
    }

    @Test fun `the language names are written in their own language everywhere`() {
        for (tag in listOf("en", "vi")) {
            assertEquals("English", inLanguage(tag).getString(R.string.language_english))
            assertEquals("Tiếng Việt", inLanguage(tag).getString(R.string.language_vietnamese))
        }
    }

    @Test fun `counts are filled in`() {
        assertEquals("3 of 4 ready", inLanguage("en").getString(R.string.setup_ready_count, 3, 4))
        assertEquals("Đã xong 3/4", inLanguage("vi").getString(R.string.setup_ready_count, 3, 4))
    }
}
