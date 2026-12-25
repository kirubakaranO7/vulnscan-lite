# VulnScan Lite

Live app: https://vulnscan-lite-rm9s.onrender.com

A web security "health report" tool that does **passive analysis only**. Only scan websites you own.

## Features
Header, SSL and CMS checks, score out of 100 with fix tips, job queue (Celery + Redis), PDF download, login with scan history, rate limiting (5 scans per minute).

## Run it (Windows)
Needs Python, Node.js and Redis (Memurai).

    python -m pip install -r requirements.txt
    python -m celery -A worker worker --pool=solo     # terminal 1
    python -m uvicorn api:app --reload                # terminal 2
    cd frontend; npm install; npm run dev             # terminal 3

Open http://localhost:5173

## Scanning logic
| Check | What is examined | Passes when | Points |
|---|---|---|---|
| Content-Security-Policy | response header | present | 15 |
| X-Frame-Options | response header | present | 15 |
| Strict-Transport-Security | response header | present | 15 |
| SSL certificate | TLS connection on port 443 | trusted and matches the site | 25 |
| Expiry | certificate end date | more than 14 days left | 10 |
| Cipher | negotiated cipher | 128 bits or more | 10 |
| CMS | generator meta tag, X-Generator header | no outdated version detected | 10 |

WordPress is compared with the latest version from api.wordpress.org. Drupal 10 and older counts as outdated. X-Powered-By is reported but not scored.

Grades: A+ 97, A 90, B+ 85, B 75, C 60, D 45, otherwise F. The header module also reports the raw +10 / -10 score.

## Limitations
A header being present does not prove it is configured well. A site that hides its CMS version passes that check. Private and internal addresses are blocked, including after redirects. A site that changes its DNS answer between the check and the connection (DNS rebinding) is not covered.
