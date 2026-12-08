package lamginx.reartama.ui

import android.content.pm.PackageInfo
import androidx.test.core.app.ApplicationProvider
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

    @Test fun `dev build of magic rear detected`() {
        val pm = context.packageManager
        shadowOf(pm).installPackage(PackageInfo().apply { packageName = "dev.kb896.aiusage.dev" })
        assertTrue(Setup.magicRearInstalled(pm))
    }
}
