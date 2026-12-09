package lamginx.reartama.service

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class TextEntryTest {
    @Test fun `clean strips controls newlines and bidi`() {
        assertEquals("abcd", TextEntry.clean("a\u0000b\nc\u202Ed", null))
        assertEquals("ab", TextEntry.clean("a\r\n\tb", null))
        assertEquals("ab", TextEntry.clean("a\u2066b\u200F", null))
    }

    @Test fun `clean caps length without splitting a surrogate pair`() {
        assertEquals(64, TextEntry.clean("x".repeat(500), null).length)
        assertEquals("xxx", TextEntry.clean("xxxxx", 3))
        assertEquals(64, TextEntry.clean("x".repeat(500), 0).length)
    }

    @Test fun `clean truncates by code point and never splits a surrogate pair`() {
        assertEquals("x", TextEntry.clean("x\uD83D\uDE00", 1))
        assertEquals("x\uD83D\uDE00", TextEntry.clean("x\uD83D\uDE00", 2))
        assertEquals("ab\uD83D\uDE00", TextEntry.clean("ab\uD83D\uDE00cd", 3))
        assertEquals("ab", TextEntry.clean("ab\uD83D\uDE00", 2))
        assertEquals("\uD83D\uDE00", TextEntry.clean("\uD83D\uDE00\uD83D\uDE01", 1))
    }

    @Test fun `clean keeps zero width joiner and variation selectors`() {
        val family = "\uD83D\uDC68\u200D\uD83D\uDC69"
        assertEquals(family, TextEntry.clean(family, null))
        val heart = "\u2764\uFE0F"
        assertEquals(heart, TextEntry.clean(heart, null))
        assertEquals("\u2764\uFE0F", TextEntry.clean("\u2764\uFE0F\u202E", null))
    }

    @Test fun `clean trims`() {
        assertEquals("Momo", TextEntry.clean("  Momo  ", null))
    }

    @Test fun `parse rejects bad json and a missing id`() {
        assertNull(TextEntry.Request.parse("not json"))
        assertNull(TextEntry.Request.parse("[1]"))
        assertNull(TextEntry.Request.parse("""{"prompt":"x"}"""))
        assertNull(TextEntry.Request.parse("""{"id":"","prompt":"x"}"""))
        assertNull(TextEntry.Request.parse("""{"id":"${"i".repeat(200)}"}"""))
    }

    @Test fun `parse caps prompt and value and defaults`() {
        val r = TextEntry.Request.parse(
            """{"id":"a","prompt":"${"p".repeat(500)}","value":"${"v".repeat(500)}","kind":"weird","maxLength":-4}""",
        )
        assertNotNull(r)
        assertEquals(120, r!!.prompt.length)
        assertEquals(256, r.value.length)
        assertEquals("text", r.kind)
        assertEquals(0, r.maxLength)
        assertEquals("", r.placeholder)
    }

    @Test fun `parse keeps number kind and maxLength and round trips`() {
        val r = TextEntry.Request.parse("""{"id":"a","prompt":"Age?","value":"5","placeholder":"n","kind":"number","maxLength":3}""")!!
        assertEquals("number", r.kind)
        assertEquals(3, r.maxLength)
        assertEquals(r, TextEntry.Request.parse(r.toJson()))
    }

    @Test fun `result json escapes quotes and script`() {
        val j = TextEntry.resultJson("a\"b", true, "x\"});alert(1);//")
        val back = kotlinx.serialization.json.Json.parseToJsonElement(j) as kotlinx.serialization.json.JsonObject
        assertEquals("x\"});alert(1);//", (back["text"] as kotlinx.serialization.json.JsonPrimitive).content)
        assertEquals("a\"b", (back["id"] as kotlinx.serialization.json.JsonPrimitive).content)
        assertFalse(j.contains("\"x\"});"))
        assertTrue(j.contains("\\\""))
    }

    @Test fun `limit falls back to 64`() {
        assertEquals(64, TextEntry.limit(0))
        assertEquals(10, TextEntry.limit(10))
    }
}
