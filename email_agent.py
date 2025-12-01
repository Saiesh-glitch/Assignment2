import sys
from time import sleep
from getpass import getpass

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException
from webdriver_manager.chrome import ChromeDriverManager

# Fixed recipient per assignment
TARGET_EMAIL = "scittest@auditram.com"


class GmailAgent:
    """
    Browser automation agent:
    1. Takes Gmail ID, password, subject and body from command prompt.
    2. Logs into Gmail using those credentials.
    3. Opens a compose window and fills the fields.
    4. Sends the email to TARGET_EMAIL.
    """

    def __init__(self, email_id: str, password: str, subject: str, body: str, headless: bool = False):
        self.email_id = email_id
        self.password = password
        self.subject = subject
        self.body = body
        self.headless = headless

        self.driver = self._create_driver()
        # single wait object for reuse
        self.wait = WebDriverWait(self.driver, 20)

    # ---------- DRIVER SETUP ----------
    def _create_driver(self):
        options = webdriver.ChromeOptions()
        options.add_argument("--start-maximized")
        # you *can* enable headless if you want to run invisibly
        if self.headless:
            options.add_argument("--headless=new")
        options.add_argument("--disable-infobars")
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--no-sandbox")
        options.add_argument("--remote-allow-origins=*")

        service = Service(ChromeDriverManager().install())
        return webdriver.Chrome(service=service, options=options)

    # ---------- HELPERS ----------
    def _wait_first_present(self, locators, timeout=15):
        """
        Try a list of locator tuples (By, value) and return
        the first element that appears and is visible.
        """
        end = WebDriverWait(self.driver, timeout)
        last_error = None
        for by, value in locators:
            try:
                elem = end.until(EC.visibility_of_element_located((by, value)))
                return elem
            except Exception as e:
                last_error = e
        raise last_error or TimeoutException("No matching element found")

    # ---------- LOGIN ----------
    def login(self):
        print("[1] Opening Gmail login page...")
        # explicit mail ServiceLogin URL is more stable
        self.driver.get(
            "https://accounts.google.com/ServiceLogin"
            "?service=mail&passive=true&continue=https://mail.google.com/"
        )

        print("[2] Typing email from command prompt...")
        email_box = self.wait.until(EC.element_to_be_clickable((By.ID, "identifierId")))
        email_box.clear()
        email_box.send_keys(self.email_id)
        email_box.send_keys(Keys.ENTER)

        print("[3] Typing password from command prompt...")
        try:
            pwd_box = self.wait.until(
                EC.element_to_be_clickable((By.NAME, "Passwd"))
            )
        except TimeoutException:
            # Some pages use a different attribute; try a few fallbacks
            pwd_box = self._wait_first_present(
                [
                    (By.NAME, "password"),
                    (By.XPATH, "//input[@type='password']"),
                    (By.XPATH, "//input[@aria-label='Enter your password']"),
                ],
                timeout=20,
            )

        pwd_box.clear()
        pwd_box.send_keys(self.password)
        pwd_box.send_keys(Keys.ENTER)

        # Wait for inbox / left sidebar to show up
        print("[4] Waiting for inbox...")
        try:
            self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div[role='navigation']"))
            )
            print("[✓] Logged into Gmail and inbox is visible.")
        except TimeoutException:
            raise RuntimeError(
                "Inbox did not load. Gmail may have blocked the login or requires extra verification."
            )

    # ---------- COMPOSE + SEND ----------
    def compose_and_send(self):
        print("[5] Opening compose window via URL...")
        compose_url = (
            "https://mail.google.com/mail/u/0/"
            "?view=cm&fs=1"
            f"&to={TARGET_EMAIL}"
        )
        # Directly open compose window – more stable than clicking the button
        self.driver.get(compose_url)

        # Let compose window render
        sleep(2.0)

        print("[6] Filling subject...")
        try:
            subject_elem = self._wait_first_present(
                [
                    (By.NAME, "subjectbox"),
                    (By.NAME, "subject"),
                    (By.CSS_SELECTOR, "input[aria-label='Subject']"),
                ],
                timeout=15,
            )
            subject_elem.click()
            subject_elem.clear()
            subject_elem.send_keys(self.subject)
        except Exception as e:
            print("[WARN] Could not set subject:", e)

        print("[7] Filling body...")
        try:
            body_elem = self._wait_first_present(
                [
                    (By.CSS_SELECTOR, "div[aria-label='Message Body'][role='textbox']"),
                    (By.CSS_SELECTOR, "div[role='textbox'][aria-label]"),
                    (By.CSS_SELECTOR, "div.Am.Al.editable[role='textbox']"),
                ],
                timeout=15,
            )
            body_elem.click()
            body_elem.send_keys(self.body)
        except Exception as e:
            raise RuntimeError(f"Could not locate message body area: {e}")

        print("[8] Triggering send...")
        try:
            # Prefer Send button
            send_btn = self._wait_first_present(
                [
                    (By.XPATH, "//div[@role='button' and @data-tooltip and contains(@data-tooltip,'Send')]"),
                    (By.XPATH, "//div[@role='button' and text()='Send']"),
                ],
                timeout=10,
            )
            send_btn.click()
            print("[✓] Send button clicked.")
        except Exception as e:
            print("[WARN] Send button not found, trying Ctrl+Enter shortcut:", e)
            # Ctrl + Enter is Gmail's shortcut for Send
            body_elem.send_keys(Keys.CONTROL, Keys.ENTER)
            print("[✓] Ctrl+Enter sent.")

        sleep(3)
        print(f"[✓] Flow complete. Email should be sent to {TARGET_EMAIL} (if Gmail accepted it).")

    # ---------- CLEANUP ----------
    def close(self):
        print("[*] Closing browser...")
        try:
            self.driver.quit()
        except WebDriverException:
            pass


def main():
    print("=== Email Automation Agent ===")

    # 1. Get inputs from command prompt (assignment requirement)
    email_id = input("Enter your Gmail ID: ").strip()
    password = getpass("Enter your Gmail password (hidden): ").strip()

    subject = input("Enter email subject: ").strip()
    print("Enter email body (end with empty line):")
    body_lines = []
    while True:
        line = input()
        if line == "":
            break
        body_lines.append(line)
    body = "\n".join(body_lines).strip()

    agent = GmailAgent(email_id=email_id, password=password, subject=subject, body=body)

    try:
        agent.login()
        agent.compose_and_send()
    except Exception as e:
        print(f"[!] ERROR during automation: {e}")
        print("    If Google shows an extra security screen or logs out, "
              "that is Gmail’s protection, not a Python bug.")
    finally:
        agent.close()


if __name__ == "__main__":
    main()
