package lamginx.reartama.rear

import android.hardware.display.DisplayManager
import android.os.Looper
import android.view.Display
import androidx.test.core.app.ApplicationProvider
import java.time.Duration
import org.junit.Assert.assertEquals
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class RearAwakeTest {
    private val context get() = ApplicationProvider.getApplicationContext<android.app.Application>()
    private var wanted = true
    private val veils = mutableListOf<LitClock.Veil>()

    private fun awake() = RearAwake(
        context,
        context.getSystemService(DisplayManager::class.java).getDisplay(Display.DEFAULT_DISPLAY),
        wanted = { wanted },
        held = { false },
        onVeil = { veils += it },
    )

    private fun pass(ms: Long) = shadowOf(Looper.getMainLooper()).idleFor(Duration.ofMillis(ms))

    @Test fun `untouched, the window dims and then goes dark`() {
        awake().start()
        pass(LitClock.BRIGHT_MS + 100)
        assertEquals(listOf(LitClock.Veil.DIM), veils)
        pass(LitClock.DIM_MS)
        assertEquals(listOf(LitClock.Veil.DIM, LitClock.Veil.DARK), veils)
    }

    @Test fun `a touch after the window is wanted again counts both stages, though nobody said so`() {
        val a = awake()
        a.start()
        // Settings > Sleep: the window stops keeping the rear lit, and the count stops with it.
        wanted = false
        pass(LitClock.BRIGHT_MS + LitClock.DIM_MS + 1_000)
        assertEquals(emptyList<LitClock.Veil>(), veils)

        // The double tap that ends the sleep.
        wanted = true
        a.activity()
        pass(LitClock.BRIGHT_MS + 100)
        assertEquals(listOf(LitClock.Veil.DIM), veils)
        pass(LitClock.DIM_MS)
        assertEquals(listOf(LitClock.Veil.DIM, LitClock.Veil.DARK), veils)
    }
}
