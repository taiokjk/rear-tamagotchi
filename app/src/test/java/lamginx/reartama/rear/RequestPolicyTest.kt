package lamginx.reartama.rear

import lamginx.reartama.rear.RequestPolicy.Decision
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class RequestPolicyTest {
    @Test fun `app assets are served`() =
        assertEquals(Decision.SERVE, RequestPolicy.decide("https://appassets.androidplatform.net/assets/tamaweb/index.html"))

    @Test fun `the game api passes through`() =
        assertEquals(Decision.PASS, RequestPolicy.decide("https://script.google.com/macros/s/x/exec"))

    @Test fun `other google hosts are blocked`() =
        assertEquals(Decision.BLOCK, RequestPolicy.decide("https://docs.google.com/x"))

    @Test fun `plain http is blocked`() {
        assertEquals(Decision.BLOCK, RequestPolicy.decide("http://script.google.com/x"))
        assertEquals(Decision.BLOCK, RequestPolicy.decide("http://appassets.androidplatform.net/assets/a"))
    }

    @Test fun `lookalike hosts are blocked`() {
        assertEquals(Decision.BLOCK, RequestPolicy.decide("https://appassets.androidplatform.net.evil.com/a"))
        assertEquals(Decision.BLOCK, RequestPolicy.decide("https://evil.com/?h=appassets.androidplatform.net"))
        assertEquals(Decision.BLOCK, RequestPolicy.decide("https://user@evil.com@script.google.com/"))
    }

    @Test fun `garbage is blocked`() = assertEquals(Decision.BLOCK, RequestPolicy.decide("not a url"))

    @Test fun `data urls pass`() = assertEquals(Decision.PASS, RequestPolicy.decide("data:image/png;base64,AAAA"))

    @Test fun `navigation stays on the asset origin`() {
        assertTrue(RequestPolicy.mayNavigate("https://appassets.androidplatform.net/assets/tamaweb/index.html"))
        assertFalse(RequestPolicy.mayNavigate("https://script.google.com/x"))
        assertFalse(RequestPolicy.mayNavigate("https://tamaweb.com/about"))
    }
}
