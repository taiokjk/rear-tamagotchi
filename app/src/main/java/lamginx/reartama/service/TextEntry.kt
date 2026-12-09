package lamginx.reartama.service

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.contentOrNull
import kotlinx.serialization.json.intOrNull
import kotlinx.serialization.json.put

/**
 * Text typed on the front screen for a field in the game. The request comes from the page, so it
 * is parsed defensively; the answer is cleaned before the page sees it and travels only as JSON.
 */
object TextEntry {
    const val DEFAULT_MAX = 64
    const val MAX_PROMPT = 120
    const val MAX_VALUE = 256
    const val MAX_PLACEHOLDER = 80
    const val MAX_ID = 64

    fun limit(maxLength: Int?): Int = if (maxLength == null || maxLength <= 0) DEFAULT_MAX else maxLength

    /**
     * Controls (newline, tab, NUL), bidi overrides and isolates removed, trimmed, at most [limit]
     * code points. Joiners and variation selectors stay, so emoji sequences survive.
     */
    fun clean(text: String, maxLength: Int?): String {
        val sb = StringBuilder()
        var i = 0
        while (i < text.length) {
            val cp = text.codePointAt(i)
            i += Character.charCount(cp)
            if (isUnwanted(cp)) continue
            sb.appendCodePoint(cp)
        }
        val max = limit(maxLength)
        var s = sb.toString().trim()
        if (s.codePointCount(0, s.length) > max) {
            s = s.substring(0, s.offsetByCodePoints(0, max)).trim()
        }
        return s
    }

    private const val ZWJ = 0x200D

    private fun isVariationSelector(cp: Int): Boolean = cp in 0xFE00..0xFE0F || cp in 0xE0100..0xE01EF

    private fun isUnwanted(cp: Int): Boolean {
        if (cp == ZWJ || isVariationSelector(cp)) return false
        if (Character.isISOControl(cp)) return true
        return when (Character.getType(cp).toByte()) {
            Character.CONTROL, Character.FORMAT, Character.LINE_SEPARATOR, Character.PARAGRAPH_SEPARATOR -> true
            else -> false
        }
    }

    /** `{id, ok, text}` for `PhoneWorld.onTextResult(...)`; [text] is cleaned by the caller. */
    fun resultJson(id: String, ok: Boolean, text: String): String = buildJsonObject {
        put("id", id)
        put("ok", ok)
        put("text", text)
    }.toString()

    data class Request(
        val id: String,
        val prompt: String,
        val value: String,
        val placeholder: String,
        val kind: String,
        val maxLength: Int,
    ) {
        val numeric: Boolean get() = kind == "number"

        fun toJson(): String = buildJsonObject {
            put("id", id)
            put("prompt", prompt)
            put("value", value)
            put("placeholder", placeholder)
            put("kind", kind)
            put("maxLength", maxLength)
        }.toString()

        companion object {
            fun parse(json: String?): Request? {
                if (json.isNullOrEmpty() || json.length > 4_000) return null
                val obj = try { Json.parseToJsonElement(json) as? JsonObject } catch (e: Exception) { null } ?: return null
                fun str(k: String) = (obj[k] as? JsonPrimitive)?.takeIf { it.isString }?.contentOrNull.orEmpty()
                val id = str("id")
                if (id.isEmpty() || id.length > MAX_ID) return null
                val max = ((obj["maxLength"] as? JsonPrimitive)?.intOrNull ?: 0).coerceAtLeast(0)
                return Request(
                    id = id,
                    prompt = str("prompt").take(MAX_PROMPT),
                    value = str("value").take(MAX_VALUE),
                    placeholder = str("placeholder").take(MAX_PLACEHOLDER),
                    kind = if (str("kind") == "number") "number" else "text",
                    maxLength = max,
                )
            }
        }
    }
}
