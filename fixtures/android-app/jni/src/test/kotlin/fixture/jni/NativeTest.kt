package fixture.jni

import org.junit.Assert.assertEquals
import org.junit.BeforeClass
import org.junit.Test

class NativeTest {
    companion object {
        @JvmStatic
        @BeforeClass
        fun load() = Native.load(System.getProperty("fixture.jni.lib"))
    }

    @Test
    fun sumsAnArray() = assertEquals(6, Native.sum(intArrayOf(1, 2, 3)))

    @Test
    fun missingClassIsNotFound() {
        val check = System.getProperty("fixture.failcase") != "true"
        assertEquals(0, Native.missingClass(check))
    }
}
