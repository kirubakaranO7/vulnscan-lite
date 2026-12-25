import json
import socket
import ssl
import time

import certifi

from scanner.safety import check_public


def check_ssl(website):
    """Connect to a website once and inspect its SSL certificate."""
    host = website.replace("https://", "").replace("http://", "").split("/")[0]
    context = ssl.create_default_context(cafile=certifi.where())  # trusted list used by requests

    try:
        check_public(host)
        with socket.create_connection((host, 443), timeout=10) as connection:
            with context.wrap_socket(connection, server_hostname=host) as secure:
                certificate = secure.getpeercert()
                cipher_name, _, bits = secure.cipher()
                tls_version = secure.version()
    except ssl.SSLCertVerificationError as error:
        return {"host": host, "valid": False, "error": error.verify_message}
    except OSError as error:
        return {"host": host, "valid": None, "error": f"Could not connect: {error}"}

    expires = ssl.cert_time_to_seconds(certificate["notAfter"])
    return {
        "host": host,
        "valid": True,
        "expires_on": certificate["notAfter"],
        "days_left": int((expires - time.time()) // 86400),
        "tls_version": tls_version,
        "cipher": cipher_name,
        "cipher_bits": bits,
        "strong_cipher": bits >= 128,
    }


if __name__ == "__main__":
    website = input("Enter a website (for example github.com): ").strip()
    print(json.dumps(check_ssl(website), indent=2))
