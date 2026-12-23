package fixture.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.size
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp

@Composable
fun Greeting(name: String, background: Color, modifier: Modifier = Modifier) {
    Text(text = name, modifier = modifier.size(96.dp, 48.dp).background(background))
}
