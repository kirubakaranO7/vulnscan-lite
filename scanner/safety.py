"""Stop the scanner from being pointed at private or internal addresses."""
import ipaddress
import socket
from urllib.parse import urljoin, urlsplit

import requests


class BlockedAddress(requests.RequestException):
    pass


def check_public(host):
    """Raise an error unless every address of this host is on the public internet."""
    if not host:
        raise BlockedAddress("Invalid website address")
    try:
        addresses = socket.getaddrinfo(host, None)
    except (OSError, UnicodeError):
        raise BlockedAddress("Website not found")
    for address in addresses:
        if not ipaddress.ip_address(address[4][0].split("%")[0]).is_global:
            raise BlockedAddress("Private and internal addresses cannot be scanned")


def safe_get(url):
    """Like requests.get, but checks the address again after every redirect."""
    for _ in range(5):
        try:
            parts = urlsplit(url)
            port = parts.port
        except ValueError:
            raise BlockedAddress("Invalid website address")
        if parts.scheme not in ("http", "https") or port not in (None, 80, 443):
            raise BlockedAddress("Only normal web addresses can be scanned")
        check_public(parts.hostname)
        response = requests.get(url, timeout=10, allow_redirects=False)
        if not response.is_redirect:
            return response
        url = urljoin(url, response.headers["Location"])
    raise BlockedAddress("Too many redirects")
