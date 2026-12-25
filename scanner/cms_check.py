import json
import re

import requests
from bs4 import BeautifulSoup

from scanner.safety import safe_get

# Drupal 10 and older no longer get security updates (as of December 2026)
OLDEST_SUPPORTED_DRUPAL = 11


def latest_wordpress():
    """Ask wordpress.org for the newest version number."""
    try:
        reply = requests.get("https://api.wordpress.org/core/version-check/1.7/", timeout=10)
        return reply.json()["offers"][0]["current"]
    except (requests.RequestException, ValueError, KeyError, IndexError):
        return None


def version_numbers(version):
    """Turn '6.4' into (6, 4, 0) so versions can be compared."""
    parts = [int(part) for part in version.split(".")]
    return tuple((parts + [0, 0])[:3])


def analyze(html, headers):
    """Look for CMS clues in a page's HTML and headers."""
    page = BeautifulSoup(html, "html.parser")
    tags = page.find_all("meta", attrs={"name": re.compile("^generator$", re.I)})
    generators = [tag.get("content", "") for tag in tags]
    generators.append(headers.get("X-Generator", ""))

    result = {
        "cms": None,
        "version": None,
        "outdated": None,  # None means "could not tell"
        "x_powered_by": headers.get("X-Powered-By"),
    }

    for text in generators:
        match = re.search(r"(WordPress|Drupal|Joomla)!?\s*([\d.]*\d)?", text, re.I)
        if not match:
            continue
        result["cms"] = match.group(1)
        result["version"] = match.group(2) or result["version"]
        if result["version"]:
            break

    version = result["version"]
    if version and result["cms"].lower() == "drupal":
        result["outdated"] = version_numbers(version)[0] < OLDEST_SUPPORTED_DRUPAL
    elif version and result["cms"].lower() == "wordpress":
        latest = latest_wordpress()
        if latest:
            result["latest_version"] = latest
            result["outdated"] = version_numbers(version) < version_numbers(latest)

    return result


def check_cms(url):
    """Visit a website once and detect which CMS it runs."""
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    try:
        response = safe_get(url)
    except requests.RequestException as error:
        return {"url": url, "error": str(error)}
    return {"url": response.url, **analyze(response.text, response.headers)}


if __name__ == "__main__":
    website = input("Enter a website (for example wordpress.org): ").strip()
    print(json.dumps(check_cms(website), indent=2))
