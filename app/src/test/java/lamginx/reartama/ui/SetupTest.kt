package lamginx.reartama.ui

import android.content.pm.PackageInfo
import androidx.test.core.app.ApplicationProvider
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.Shadows.shadowOf

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class SetupTest {
    private val context get() = ApplicationProvider.getApplicationContext<android.app.Application>()

    @Test fun `magic rear detected`() {
        val pm = context.packageManager
        assertFalse(Setup.magicRearInstalled(pm))
        shadowOf(pm).installPackage(PackageInfo().apply { packageName = "dev.kb896.aiusage" })
        assertTrue(Setup.magicRearInstalled(pm))
    }

    @Test fun `the rows are in English on an English phone`() {
        assertEquals("Display over other apps", Setup.steps(context).first().title)
    }

    @Test @Config(qualifiers = "vi") fun `the rows are in Vietnamese on a Vietnamese phone`() {
        val steps = Setup.steps(context)
        assertEquals("Hiển thị trên các ứng dụng khác", steps.first().title)
        assertEquals(Setup.Row.entries.toList(), steps.map { it.row })
    }

    @Test fun `dev build of magic rear detected`() {
        val pm = context.packageManager
        shadowOf(pm).installPackage(PackageInfo().apply { packageName = "dev.kb896.aiusage.dev" })
        assertTrue(Setup.magicRearInstalled(pm))
    }
}
