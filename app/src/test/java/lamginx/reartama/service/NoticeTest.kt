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
        assertTrue(book.accept(notice("k"), 0))
        assertTrue(book.holds("k"))
        assertFalse(book.holds("unknown"))
        assertFalse(book.holds(""))
    }

    @Test fun `book remove and prune`() {
        val book = NoticeBook()
        book.accept(notice("a", text = "1"), 0)
        book.accept(notice("b", text = "2"), 0)
        book.accept(notice("c", text = "3"), 0)
        assertTrue(book.remove("a"))
        assertFalse(book.remove("a"))
        assertTrue(book.prune(setOf("b")))
        assertEquals(listOf("b"), book.all().map { it.key })
        assertFalse(book.prune(setOf("b")))
    }

    @Test fun `book drops an identical repeat within the window only`() {
        val book = NoticeBook(dedupeMs = 3_000)
        assertTrue(book.accept(notice("k"), 1_000))
        assertFalse(book.accept(notice("k"), 1_002))
        assertTrue(book.accept(notice("k", text = "edited"), 1_003))
        assertTrue(book.accept(notice("k", text = "edited"), 9_000))
    }

    @Test fun `book evicts the oldest past its bound`() {
        val book = NoticeBook(max = 2)
        book.accept(notice("a", text = "1"), 0)
        book.accept(notice("b", text = "2"), 0)
        book.accept(notice("c", text = "3"), 0)
        assertEquals(listOf("b", "c"), book.all().map { it.key })
        assertFalse(book.holds("a"))
    }

    @Test fun `private content hides while locked`() {
        assertTrue(NoticePrivacy.mayShowContent(locked = false, visibility = -1))
        assertTrue(NoticePrivacy.mayShowContent(locked = true, visibility = NoticePrivacy.VISIBILITY_PUBLIC))
        assertFalse(NoticePrivacy.mayShowContent(locked = true, visibility = 0))
        assertFalse(NoticePrivacy.mayShowContent(locked = true, visibility = -1))
    }
}
