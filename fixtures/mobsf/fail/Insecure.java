package fixture;

import javax.crypto.Cipher;

/** A weak cipher: the semgrep rule weak_cipher is a high finding. The fail case of android-mobsf. */
final class Insecure {
    private Insecure() {}

    static Cipher weakCipher() throws Exception {
        return Cipher.getInstance("DES");
    }
}
