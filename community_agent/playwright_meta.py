"""Browser-automation alternative to the Graph API for Facebook/Instagram.

community_agent/social_watch.py and draft_replies.py use Meta's official,
free Graph API. This module is a second, independent path for the same
two platforms using Playwright (direct login + page interaction), for
cases where the Graph API's scopes or rate limits turn out to be too
limited. It does not replace the Graph API path — both are kept.

Real risk to know before using this: Meta's anti-automation detection is
at least as aggressive as Google's (see youtube_agent/README.md for the
same risk accepted there), and arguably worse specifically on Instagram.
A scripted login is more likely to trigger a checkpoint/CAPTCHA than the
official API ever would. Prefer the Graph API path whenever it covers the
need; fall back to this one only when it doesn't.

Selectors below were verified against the live login pages on
2026-12-23 — Meta renders these forms without stable CSS ids (Facebook's
input ids are React-generated and change on every page load), so every
selector here targets the `name` attribute instead, which was the stable
part. Selectors on a social platform drift: re-verify before relying on
this in production, the same way youtube_agent/README.md already flags
for YouTube Studio's UI.

One real bug found and fixed while verifying this, worth keeping in mind
for any similar automation: the visible "Log in" button is NOT the
`input[type="submit"]` that sits in the DOM — that input exists but is
hidden (`is_visible()` is False), so clicking it just times out silently,
retrying forever against an element Playwright can see but never click.
The actual visible button is a `div[role="button"]`, but its label is
locale-dependent ("Log in" vs "Se connecter"...), so instead of chasing
that, submission here uses `page.press(..., "Enter")` on the password
field — the native, locale-independent way a form submits. Confirmed for
real on both platforms: submitting with a fake password returns Meta's
actual "information you entered is incorrect" error, not a silent no-op.

A second real finding, this one a warning rather than a bug: on a later
attempt from the same test session, Facebook stopped showing the normal
password form at all and switched to a QR-code login screen instead —
exactly the kind of anti-automation response flagged as a risk above,
triggered after only a handful of attempts in a short time from one IP.
Repeated automated login attempts were stopped here once this appeared,
rather than retried. On a real deployment this means: expect Facebook
(and likely Instagram) to vary what it shows a script between attempts,
and do not loop login attempts automatically — a QR/checkpoint screen
needs a human, not a retry.
"""

from playwright.sync_api import Browser, Page, sync_playwright

CHROMIUM_EXECUTABLE_PATH = "/opt/pw-browsers/chromium"

FACEBOOK_LOGIN_URL = "https://www.facebook.com/login"
INSTAGRAM_LOGIN_URL = "https://www.instagram.com/accounts/login/"


def launch_browser(headless: bool = True) -> Browser:
    """Launches the pre-installed Chromium with the flags this sandbox needs.

    Args:
        headless: Whether to run without a visible window. Keep True for
            any unattended/scheduled run; False only for local debugging
            on a machine with a display.

    Returns:
        A connected Playwright Browser instance. Caller is responsible for
        closing it.
    """
    playwright = sync_playwright().start()
    return playwright.chromium.launch(
        executable_path=CHROMIUM_EXECUTABLE_PATH,
        headless=headless,
        args=["--no-sandbox"],
    )


def login_facebook(browser: Browser, email: str, password: str) -> Page:
    """Logs into Facebook with a direct username/password form fill.

    Verified against the live page on 2026-12-23: the form has no stable
    id, only name="email" (text) and name="pass" (password). Submission
    is done by pressing Enter in the password field, not by clicking
    input[type="submit"] — see the module docstring for why.

    Args:
        browser: An open Browser from launch_browser().
        email: Facebook account email or phone number.
        password: Facebook account password.

    Returns:
        The Page, already navigated past submission. Caller must check
        the resulting URL/content themselves — this function does not
        verify login succeeded, since that requires real credentials to
        test and was not done here (see README.md).
    """
    page = browser.new_page()
    page.goto(FACEBOOK_LOGIN_URL, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_selector('input[name="pass"]', timeout=15000)
    page.fill('input[name="email"]', email)
    page.fill('input[name="pass"]', password)
    page.press('input[name="pass"]', "Enter")
    page.wait_for_load_state("networkidle")
    return page


def login_instagram(browser: Browser, email: str, password: str) -> Page:
    """Logs into Instagram with a direct username/password form fill.

    Verified against the live page on 2026-12-23: the form uses
    name="email" (text, despite the field accepting a username too) and
    name="pass" (password), submitted the same way as Facebook — Enter in
    the password field, not a button click (see module docstring).

    Args:
        browser: An open Browser from launch_browser().
        email: Instagram account email, phone number or username.
        password: Instagram account password.

    Returns:
        The Page, already navigated past submission. Caller must check
        the resulting URL/content themselves — not verified here, same
        limitation as login_facebook.
    """
    page = browser.new_page()
    page.goto(INSTAGRAM_LOGIN_URL, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_selector('input[name="pass"]', timeout=15000)
    page.fill('input[name="email"]', email)
    page.fill('input[name="pass"]', password)
    page.press('input[name="pass"]', "Enter")
    page.wait_for_load_state("networkidle")
    return page
