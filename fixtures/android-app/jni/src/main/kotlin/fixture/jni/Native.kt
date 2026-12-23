package fixture.jni

object Native {
    fun load(path: String) = System.load(path)

    @JvmStatic external fun sum(values: IntArray): Int

    @JvmStatic external fun missingClass(check: Boolean): Int
}
