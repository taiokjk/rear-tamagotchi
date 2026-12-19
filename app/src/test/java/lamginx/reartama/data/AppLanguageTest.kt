package lamginx.reartama.data

import androidx.test.core.app.ApplicationProvider
import java.util.Locale
import lamginx.reartama.rear.PhoneBridge
import lamginx.reartama.rear.RearGeometry
import org.junit.Assert.assertEquals
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class AppLanguageTest {
    private val context get() = ApplicationProvider.getApplicationContext<android.app.Application>()

    @Test fun `only a Vietnamese locale is Vietnamese`() {
        assertEquals(AppLanguage.VI, AppLanguage.of(Locale("vi", "VN")))
        assertEquals(AppLanguage.VI, AppLanguage.of(Locale("vi")))
        assertEquals(AppLanguage.EN, AppLanguage.of(Locale.ENGLISH))
        assertEquals(AppLanguage.EN, AppLanguage.of(Locale.FRENCH))
        assertEquals(AppLanguage.EN, AppLanguage.of(Locale.ROOT))
    }

    @Test fun `tags are the ones the page expects`() {
        assertEquals("en", AppLanguage.EN.tag)
        assertEquals("vi", AppLanguage.VI.tag)
    }

    @Test fun `a phone in English is English`() {
        assertEquals(AppLanguage.EN, AppLanguage.effective(context))
    }

    @Test @Config(qualifiers = "vi") fun `a phone in Vietnamese is Vietnamese with no choice made`() {
        assertEquals(AppLanguage.VI, AppLanguage.effective(context))
    }

    @Test @Config(qualifiers = "fr") fun `any other phone language is English`() {
        assertEquals(AppLanguage.EN, AppLanguage.effective(context))
    }

    @Test fun `the page is told en`() {
        assertEquals("en", PhoneBridge(context, RearGeometry.of(context)).language())
    }

    @Test @Config(qualifiers = "vi") fun `the page is told vi`() {
        assertEquals("vi", PhoneBridge(context, RearGeometry.of(context)).language())
    }
}
