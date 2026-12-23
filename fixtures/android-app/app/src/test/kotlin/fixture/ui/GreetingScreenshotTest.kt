package fixture.ui

import androidx.compose.ui.graphics.Color
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onRoot
import com.github.takahirom.roborazzi.RobolectricDeviceQualifiers
import com.github.takahirom.roborazzi.captureRoboImage
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = RobolectricDeviceQualifiers.Pixel5)
class GreetingScreenshotTest {
    @get:Rule
    val rule = createComposeRule()

    @Test
    fun greeting() {
        val failcase = System.getProperty("fixture.failcase") == "true"
        rule.setContent { Greeting("Hi", if (failcase) Color.Red else Color.Blue) }
        rule.onRoot().captureRoboImage("src/test/snapshots/greeting.png")
    }
}
