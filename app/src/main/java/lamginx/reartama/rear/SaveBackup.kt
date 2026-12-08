package lamginx.reartama.rear

import android.util.Log
import java.io.File
import java.nio.file.Files
import java.nio.file.StandardCopyOption
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject

/**
 * A copy of the pet's save kept outside WebView storage, which can be cleared or rebuilt.
 * The page controls what it sends, so input is size-capped and must be a JSON object; reads
 * fail closed (null, never an exception).
 */
class SaveBackup(
    private val dir: File,
    private val maxBytes: Int = MAX_BYTES,
    private val writeBytes: (File, ByteArray) -> Unit = { f, b -> f.writeBytes(b) },
    private val warn: (String, Throwable?) -> Unit = { m, e -> Log.w(TAG, m, e) },
) {
    private val main = File(dir, "pet-save.json")
    private val previous = File(dir, "pet-save.json.bak")
    private val temp = File(dir, "pet-save.json.tmp")

    @Synchronized
    fun write(json: String): Boolean {
        val bytes = json.toByteArray(Charsets.UTF_8)
        if (bytes.isEmpty() || bytes.size > maxBytes) {
            warn("backup rejected: ${bytes.size} bytes", null)
            return false
        }
        if (!isJsonObject(json)) {
            warn("backup rejected: not a JSON object", null)
            return false
        }
        return try {
            dir.mkdirs()
            writeBytes(temp, bytes)
            if (main.exists()) {
                Files.copy(main.toPath(), previous.toPath(), StandardCopyOption.REPLACE_EXISTING)
            }
            Files.move(temp.toPath(), main.toPath(), StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING)
            true
        } catch (e: Exception) {
            warn("backup write failed", e)
            temp.delete()
            false
        }
    }

    @Synchronized
    fun read(): String? = readValid(main) ?: readValid(previous)

    private fun readValid(file: File): String? = try {
        when {
            !file.isFile -> null
            file.length() > maxBytes -> {
                warn("${file.name} too large: ${file.length()}", null)
                null
            }
            else -> file.readText(Charsets.UTF_8).takeIf { isJsonObject(it) }
                ?: run { warn("${file.name} is corrupt", null); null }
        }
    } catch (e: Exception) {
        warn("backup read failed: ${file.name}", e)
        null
    }

    private fun isJsonObject(s: String): Boolean = try {
        Json.parseToJsonElement(s) is JsonObject
    } catch (e: Exception) {
        false
    }

    companion object {
        private const val TAG = "ReartamaBackup"

        /** Set from a measured Tamaweb save; see task-7-report.md. */
        const val MAX_BYTES = 8 * 1024 * 1024
    }
}
