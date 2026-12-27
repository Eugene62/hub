package com.icons8.hub.mobile.hubview

import java.net.URLDecoder

/** A download's own name in its Content-Disposition: `filename*` (RFC 5987), which the system's URLUtil does not read —
 *  the hub writes it for a name that is not ASCII, beside a plain one with the letters lost. */
object Disposition {
    private val NAMED = Regex("""(?:^|;)\s*filename\*\s*=\s*"?UTF-8'[^']*'([^;"\s]+)""", RegexOption.IGNORE_CASE)

    /** The name, of its path the last part only; null — none, or not one to give a file. */
    fun name(disposition: String?): String? {
        val coded = NAMED.find(disposition ?: return null)?.groupValues?.get(1) ?: return null
        val name = try {
            URLDecoder.decode(coded.replace("+", "%2B"), "UTF-8")
        } catch (e: IllegalArgumentException) {
            return null
        }
        return name.substringAfterLast('/').substringAfterLast('\\').filterNot { it.isISOControl() }.trim()
            .takeIf { it.isNotEmpty() && it.trim('.').isNotEmpty() }
    }
}
