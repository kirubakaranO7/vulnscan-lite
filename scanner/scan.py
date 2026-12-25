import json

from scanner.cms_check import check_cms
from scanner.headers import check_headers
from scanner.report import build_report
from scanner.ssl_check import check_ssl


def run_scan(website):
    """Run all three checks and return one report."""
    headers = check_headers(website)
    ssl_result = check_ssl(website)
    cms = check_cms(website)
    return {
        "website": website,
        "headers": headers,
        "ssl": ssl_result,
        "cms": cms,
        "report": build_report(headers, ssl_result, cms),
    }


if __name__ == "__main__":
    website = input("Enter a website you want to scan: ").strip()
    print(json.dumps(run_scan(website), indent=2))
