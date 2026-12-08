package lamginx.reartama.rear

import java.io.File
import java.io.IOException
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class SaveBackupTest {
    @get:Rule val tmp = TemporaryFolder()

    private fun backup(maxBytes: Int = SaveBackup.MAX_BYTES) = SaveBackup(tmp.root, maxBytes, warn = { _, _ -> })

    private val a = """{"v":1,"local":{"pet":"a"},"idb":{},"at":1}"""
    private val b = """{"v":1,"local":{"pet":"b"},"idb":{},"at":2}"""

    @Test fun `round trips`() {
        val s = backup()
        assertTrue(s.write(a))
        assertEquals(a, s.read())
    }

    @Test fun `rejects empty and non-JSON`() {
        val s = backup()
        assertTrue(s.write(a))
        assertFalse(s.write(""))
        assertFalse(s.write("not json"))
        assertFalse(s.write("[1,2]"))
        assertFalse(s.write("\"str\""))
        assertEquals(a, s.read())
    }

    @Test fun `rejects oversize`() {
        val s = backup(64)
        assertTrue(s.write(a))
        val big = """{"k":"${"x".repeat(100)}"}"""
        assertFalse(s.write(big))
        assertEquals(a, s.read())
    }

    @Test fun `rejects oversize measured in bytes not chars`() {
        val s = backup(20)
        assertFalse(s.write("""{"k":"${"é".repeat(10)}"}"""))
    }

    @Test fun `write is atomic and keeps the previous as bak`() {
        val s = backup()
        s.write(a)
        s.write(b)
        assertEquals(b, File(tmp.root, "pet-save.json").readText())
        assertEquals(a, File(tmp.root, "pet-save.json.bak").readText())
        assertFalse(File(tmp.root, "pet-save.json.tmp").exists())
    }

    @Test fun `a failed temp write leaves the old backup`() {
        val s = SaveBackup(tmp.root, writeBytes = { _, _ -> throw IOException("disk full") }, warn = { _, _ -> })
        File(tmp.root, "pet-save.json").writeText(a)
        assertFalse(s.write(b))
        assertEquals(a, s.read())
        assertFalse(File(tmp.root, "pet-save.json.tmp").exists())
    }

    @Test fun `read returns null when missing`() {
        assertNull(backup().read())
    }

    @Test fun `corrupt file reads as null`() {
        File(tmp.root, "pet-save.json").writeText("{trunc")
        assertNull(backup().read())
    }

    @Test fun `oversize file on disk reads as null`() {
        File(tmp.root, "pet-save.json").writeText(a)
        assertNull(backup(10).read())
    }

    @Test fun `corrupt main falls back to the previous backup`() {
        val s = backup()
        s.write(a)
        s.write(b)
        File(tmp.root, "pet-save.json").writeText("{trunc")
        assertEquals(a, s.read())
    }

    @Test fun `main missing after a kill between renames falls back to bak`() {
        File(tmp.root, "pet-save.json.bak").writeText(a)
        assertEquals(a, backup().read())
    }
}
