package lamginx.reartama.service

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class NoticeTest {
    private fun show(
        ongoing: Boolean = false,
        groupSummary: Boolean = false,
        pkg: String = "com.whatsapp",
        own: String = "lamginx.reartama",
        title: String = "Ann",
        text: String = "hi",
    ) = NoticeFilter.show(ongoing, groupSummary, pkg, own, title, text)

    private fun notice(
        key: String = "k",
        title: String = "t",
        text: String = "x",
        lines: List<String> = emptyList(),
    ) = Notice(key, "com.a.b", "A", title, text, lines, 1L, "/notice-icons/com.a.b.png")

    @Test fun `an ordinary notification shows`() = assertTrue(show())

    @Test fun `ongoing does not show`() = assertFalse(show(ongoing = true))

    @Test fun `a group summary does not show`() = assertFalse(show(groupSummary = true))

    @Test fun `our own does not show`() = assertFalse(show(pkg = "lamginx.reartama"))

    @Test fun `our debug build's own does not show`() = assertFalse(show(pkg = "lamginx.reartama.dev", own = "lamginx.reartama.dev"))

    @Test fun `no words does not show`() {
        assertFalse(show(title = "", text = ""))
        assertFalse(show(title = "  ", text = "\n"))
    }

    @Test fun `a title or a text alone shows`() {
        assertTrue(show(title = "", text = "only text"))
        assertTrue(show(title = "only title", text = ""))
    }

    @Test fun `toJson round-trips lines and escapes quotes and newlines`() {
        val n = notice(title = "say \"hi\"", text = "a\nb", lines = listOf("one \"q\"", "two\nthree", "</script>"))
        val raw = n.toJson()
        assertFalse("a raw newline would break a JS string", raw.contains('\n'))
        val o = Json.parseToJsonElement(raw).jsonObject
        assertEquals("say \"hi\"", o["title"]!!.jsonPrimitive.content)
        assertEquals("a\nb", o["text"]!!.jsonPrimitive.content)
        assertEquals(listOf("one \"q\"", "two\nthree", "</script>"), o["lines"]!!.jsonArray.map { it.jsonPrimitive.content })
        assertEquals("/notice-icons/com.a.b.png", o["icon"]!!.jsonPrimitive.content)
        assertEquals(1L, o["postedAt"]!!.jsonPrimitive.content.toLong())
    }

    @Test fun `the json has exactly the contract's fields`() {
        val o = Json.parseToJsonElement(notice().toJson()).jsonObject
        assertEquals(setOf("key", "pkg", "app", "title", "text", "lines", "postedAt", "icon"), o.keys)
    }

    @Test fun `of caps text lengths and line count`() {
        val long = "x".repeat(1000)
        val n = Notice.of("k", "com.a.b", long, long, long, List(20) { long }, 5L)
        assertEquals(Notice.MAX_APP, n.app.length)
        assertEquals(Notice.MAX_TITLE, n.title.length)
        assertEquals(Notice.MAX_TEXT, n.text.length)
        assertEquals(Notice.MAX_LINES, n.lines.size)
        assertTrue(n.lines.all { it.length == Notice.MAX_LINE })
    }

    @Test fun `capping never leaves half a surrogate pair`() {
        val s = "a".repeat(Notice.MAX_TITLE - 1) + "\uD83D\uDE00"
        val capped = Notice.cap(s, Notice.MAX_TITLE)
        assertEquals(Notice.MAX_TITLE - 1, capped.length)
    }

    @Test fun `cap of null is empty`() = assertEquals("", Notice.cap(null, 5))

    @Test fun `icon path only for plain package names`() {
        assertEquals("/notice-icons/com.whatsapp.png", Notice.iconPath("com.whatsapp"))
        assertEquals("", Notice.iconPath("../../etc/passwd"))
        assertEquals("", Notice.iconPath("a/b.c"))
        assertEquals("", Notice.iconPath(""))
        assertEquals("", Notice.iconPath("nodots"))
    }

    @Test fun `listJson is an array of notices`() {
        val arr = Json.parseToJsonElement(Notice.listJson(listOf(notice("a"), notice("b")))).jsonArray
        assertEquals(listOf("a", "b"), arr.map { it.jsonObject["key"]!!.jsonPrimitive.content })
        assertEquals("[]", Notice.listJson(emptyList()))
    }

    @Test fun `book only holds what it was given`() {
        val book = NoticeBook()
        assertFalse(book.holds("k"))
        assertTrue(book.accept(Held(notice("k"), 1), 0))
        assertTrue(book.holds("k"))
        assertFalse(book.holds("unknown"))
        assertFalse(book.holds(""))
    }

    @Test fun `book remove and prune`() {
        val book = NoticeBook()
        book.accept(Held(notice("a", text = "1"), 1), 0)
        book.accept(Held(notice("b", text = "2"), 1), 0)
        book.accept(Held(notice("c", text = "3"), 1), 0)
        assertTrue(book.remove("a"))
        assertFalse(book.remove("a"))
        assertTrue(book.prune(setOf("b")))
        assertEquals(listOf("b"), book.all().map { it.notice.key })
        assertFalse(book.prune(setOf("b")))
    }

    @Test fun `book drops an identical repeat within the window only`() {
        val book = NoticeBook(dedupeMs = 3_000)
        assertTrue(book.accept(Held(notice("k"), 1), 1_000))
        assertFalse(book.accept(Held(notice("k"), 1), 1_002))
        assertTrue(book.accept(Held(notice("k", text = "edited"), 1), 1_003))
        assertTrue(book.accept(Held(notice("k", text = "edited"), 1), 9_000))
    }

    @Test fun `book evicts the oldest past its bound`() {
        val book = NoticeBook(max = 2)
        book.accept(Held(notice("a", text = "1"), 1), 0)
        book.accept(Held(notice("b", text = "2"), 1), 0)
        book.accept(Held(notice("c", text = "3"), 1), 0)
        assertEquals(listOf("b", "c"), book.all().map { it.notice.key })
        assertFalse(book.holds("a"))
    }

    @Test fun `private content hides while locked`() {
        assertTrue(NoticePrivacy.mayShowContent(locked = false, visibility = -1))
        assertTrue(NoticePrivacy.mayShowContent(locked = true, visibility = NoticePrivacy.VISIBILITY_PUBLIC))
        assertFalse(NoticePrivacy.mayShowContent(locked = true, visibility = 0))
        assertFalse(NoticePrivacy.mayShowContent(locked = true, visibility = -1))
    }

    @Test fun `lock screen showing all content lets private words through but never secret ones`() {
        assertTrue(NoticePrivacy.mayShowContent(locked = true, visibility = 0, allowPrivate = true))
        assertFalse(NoticePrivacy.mayShowContent(locked = true, visibility = -1, allowPrivate = true))
        assertEquals("secret", NoticePrivacy.redact(held(0), locked = true, allowPrivate = true).title)
        assertEquals(listOf("l"), NoticePrivacy.redact(held(0), locked = true, allowPrivate = true).lines)
        assertEquals("", NoticePrivacy.redact(held(-1), locked = true, allowPrivate = true).title)
    }

    @Test fun `a channel set to hide content lowers the notice's visibility, never raises it`() {
        assertEquals(0, NoticePrivacy.effectiveVisibility(0, NoticePrivacy.NO_OVERRIDE))
        assertEquals(-1, NoticePrivacy.effectiveVisibility(0, -1))
        assertEquals(0, NoticePrivacy.effectiveVisibility(1, 0))
        assertEquals(-1, NoticePrivacy.effectiveVisibility(-1, 1))
    }

    private fun held(vis: Int, pt: String = "", px: String = "") =
        Held(notice(title = "secret", text = "body", lines = listOf("l")), vis, pt, px)

    @Test fun `redact leaves everything when unlocked`() {
        assertEquals("secret", NoticePrivacy.redact(held(0), locked = false).title)
    }

    @Test fun `redact while locked strips a private notice to its public words`() {
        val r = NoticePrivacy.redact(held(0, "New message", "Tap to see"), locked = true)
        assertEquals("New message", r.title)
        assertEquals("Tap to see", r.text)
        assertEquals(emptyList<String>(), r.lines)
        assertEquals("com.a.b", r.pkg)
        assertEquals("/notice-icons/com.a.b.png", r.icon)
    }

    @Test fun `redact while locked with no public version leaves the app only`() {
        val r = NoticePrivacy.redact(held(-1), locked = true)
        assertEquals("", r.title); assertEquals("", r.text)
    }

    @Test fun `redact keeps a public notice while locked`() {
        assertEquals("secret", NoticePrivacy.redact(held(NoticePrivacy.VISIBILITY_PUBLIC), locked = true).title)
    }

    @Test fun `redact is decided per call so unlock restores and lock strips`() {
        val h = held(0, "pub", "")
        assertEquals("pub", NoticePrivacy.redact(h, true).title)
        assertEquals("secret", NoticePrivacy.redact(h, false).title)
        assertEquals("pub", NoticePrivacy.redact(h, true).title)
    }

    @Test fun `open throttle ignores the same key within 2s and any open within 1s`() {
        val t = OpenThrottle()
        assertTrue(t.allow("a", 10_000))
        assertFalse(t.allow("b", 10_500))
        assertTrue(t.allow("b", 11_000))
        assertFalse(t.allow("a", 11_500))
        assertTrue(t.allow("a", 12_000))
        assertFalse(t.allow("a", 12_100))
    }

    private fun n(key: String, pkg: String) = notice(key).copy(pkg = pkg)

    @Test fun `carousel selection keeps the newest per app for the newest apps`() {
        val all = listOf(n("a1", "p.a"), n("a2", "p.a"), n("b1", "p.b"), n("a3", "p.a"), n("a4", "p.a"))
        val sel = NoticeSelection.forCarousel(all, apps = 8, perApp = 3).map { it.key }
        assertEquals(listOf("a2", "b1", "a3", "a4"), sel)
    }

    @Test fun `carousel selection drops the oldest apps past the limit`() {
        val all = (1..10).map { n("k$it", "p.app$it") }
        val sel = NoticeSelection.forCarousel(all).map { it.key }
        assertEquals((3..10).map { "k$it" }, sel)
        assertEquals(24, NoticeSelection.forCarousel((1..100).map { n("x$it", "p.a${it % 20}") }).size)
    }

    @Test fun `relayable excludes ongoing, not clearable, media and service or progress`() {
        assertTrue(NoticeFilter.relayable(true, false, "msg", false))
        assertTrue(NoticeFilter.relayable(true, false, null, false))
        assertFalse(NoticeFilter.relayable(false, false, null, false))
        assertFalse(NoticeFilter.relayable(true, true, null, false))
        assertFalse(NoticeFilter.relayable(true, false, "service", false))
        assertFalse(NoticeFilter.relayable(true, false, "progress", false))
        assertFalse(NoticeFilter.relayable(true, false, "transport", false))
        assertFalse(NoticeFilter.relayable(true, false, null, true))
    }

    @Test fun `no keyguard counts as locked`() = assertTrue(NoticePrivacy.isLocked(false, false, false, true))

    @Test fun `insecure device with the front off is not locked`() = assertFalse(NoticePrivacy.isLocked(true, false, false, false))

    @Test fun `secure device with the front off is locked`() = assertTrue(NoticePrivacy.isLocked(true, false, true, false))

    @Test fun `secure device unlocked and interactive is not locked`() = assertFalse(NoticePrivacy.isLocked(true, false, true, true))

    @Test fun `a device locked by its credential is locked`() = assertTrue(NoticePrivacy.isLocked(true, true, true, true))

    @Test fun `unlocked falls back to public words when its own are blank`() {
        val h = Held(notice(title = "", text = ""), 0, "pub title", "pub text")
        val r = NoticePrivacy.redact(h, locked = false)
        assertEquals("pub title", r.title); assertEquals("pub text", r.text)
        val own = Held(notice(title = "mine", text = ""), 0, "pub", "pub")
        assertEquals("mine", NoticePrivacy.redact(own, locked = false).title)
    }
}
