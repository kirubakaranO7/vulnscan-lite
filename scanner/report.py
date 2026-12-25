FIXES = {
    "Content-Security-Policy": 'Nginx: add_header Content-Security-Policy "default-src \'self\'" always;  (test it first, it can block scripts and images)',
    "X-Frame-Options": 'Nginx: add_header X-Frame-Options "SAMEORIGIN" always;',
    "Strict-Transport-Security": 'Nginx: add_header Strict-Transport-Security "max-age=31536000" always;  (only once HTTPS works everywhere)',
    "Valid SSL certificate": "Get a free certificate: sudo certbot --nginx",
    "Certificate not expiring soon": "Renew it: sudo certbot renew",
    "Strong cipher": "Nginx: ssl_protocols TLSv1.2 TLSv1.3;",
    "No outdated CMS detected": "Back up the site, then update the CMS to a supported version.",
}


def grade(score):
    for minimum, letter in [(97, "A+"), (90, "A"), (85, "B+"), (75, "B"), (60, "C"), (45, "D")]:
        if score >= minimum:
            return letter
    return "F"


def build_report(headers, ssl_result, cms):
    """Turn the raw results into a score out of 100 with pass/fail checks."""
    if "error" in headers:
        return {"error": "Could not reach this website."}

    valid = ssl_result.get("valid") is True
    # (name, passed, points)
    checks = [(c["header"], c["present"], 15) for c in headers["checks"]]
    checks += [
        ("Valid SSL certificate", valid, 25),
        ("Certificate not expiring soon", valid and ssl_result["days_left"] > 14, 10),
        ("Strong cipher", valid and ssl_result["strong_cipher"], 10),
        ("No outdated CMS detected", cms.get("outdated") is not True, 10),
    ]
    score = sum(points for _, passed, points in checks if passed)
    return {
        "score": score,
        "grade": grade(score),
        "checks": [
            {"name": name, "passed": passed, "fix": None if passed else FIXES[name]}
            for name, passed, _ in checks
        ],
    }
