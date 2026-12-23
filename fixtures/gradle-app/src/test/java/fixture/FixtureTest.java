package fixture;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;

class FixtureTest {
    @Test
    void sumIsCorrect() {
        assertEquals(4, 2 + 2);
    }

    // Runs only with -Pfailcase, so the caller harness has a failing Gradle build.
    @Test
    @Tag("failcase")
    void sumIsWrong() {
        assertEquals(5, 2 + 2);
    }
}
