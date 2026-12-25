import json

import requests

from scanner.safety import safe_get

SECURITY_HEADERS = [
    "Content-Security-Policy",
    "X-Frame-Options",
    "Strict-Transport-Security",
]


def check_headers(url):
    """Visit a website once and report which security headers it sends."""
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    try:
        response = safe_get(url)
    except requests.RequestException as error:
        return {"url": url, "error": str(error)}

    results = []
    score = 0
    for name in SECURITY_HEADERS:
        present = name in response.headers
        score += 10 if present else -10
        results.append({"header": name, "present": present})

    return {"url": response.url, "score": score, "checks": results}


if __name__ == "__main__":
    website = input("Enter a website (for example github.com): ").strip()
    print(json.dumps(check_headers(website), indent=2))
