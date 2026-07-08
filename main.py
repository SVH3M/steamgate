"""Steam Gate — productive-unlock gatekeeper for Steam (and other apps).

Run with:  pythonw main.py     (install.bat sets this up at startup)
Requires:  Python 3.9+, `pip install pywebview`
"""

import os
import socket
import sys
import threading
import time
import webbrowser

import webview

import challenges
import leetcode_api
import procwatch
from db import Database

FROZEN = getattr(sys, "frozen", False)  # running as a PyInstaller exe
APP_DIR = (sys._MEIPASS if FROZEN
           else os.path.dirname(os.path.abspath(__file__)))
POLL_SECONDS = 2
LOCK_PORT = 47653


class Api:
    def __init__(self):
        self.db = Database()
        self.locked = True
        self.intercepted = None      # app name that just got blocked
        self.session_watch = False   # True while an unlocked session runs
        self.current = None          # active challenge (holds the answer)
        self.window = None

    # ------------------------------------------------------------- state --
    def get_state(self):
        intercepted, self.intercepted = self.intercepted, None
        return {
            "locked": self.locked,
            "intercepted": intercepted,
            "settings": self.db.settings(),
            "stats": self.db.stats(),
        }

    # -------------------------------------------------------- challenges --
    def get_challenge(self, bonus=False):
        s = self.db.settings()
        kind = challenges.pick_kind(s["weights"])
        if bonus and kind == "leetcode":
            kind = "math"  # keep the bonus problem quick

        if kind == "leetcode":
            prob = leetcode_api.pick_problem(s)
            self.current = {
                "kind": "leetcode", "problem": prob, "bonus": bonus,
                "started": time.time(), "opened": False,
                "xp": challenges.XP["leetcode"].get(prob["difficulty"], 150),
            }
            return {"kind": "leetcode", "title": prob["title"],
                    "difficulty": prob["difficulty"], "url": prob["url"],
                    "source": prob["source"], "xp": self.current["xp"],
                    "username_set": bool(s.get("lc_username")), "bonus": bonus}

        ch = challenges.generate(kind, s)
        self.current = {**ch, "bonus": bonus, "started": time.time()}
        xp = challenges.XP["bonus"] if bonus else ch["xp"]
        return {"kind": ch["kind"], "category": ch["category"],
                "difficulty": ch["difficulty"], "prompt": ch["prompt"],
                "xp": xp, "bonus": bonus}

    def submit_answer(self, answer):
        cur = self.current
        if not cur or cur["kind"] == "leetcode":
            return {"correct": False, "message": "No active challenge."}
        if challenges.check_numeric(answer, cur["_answer"]):
            return self._succeed()
        return {"correct": False, "message": "Not quite — try again."}

    # ---------------------------------------------------------- leetcode --
    def open_leetcode(self):
        cur = self.current
        if cur and cur["kind"] == "leetcode":
            if not cur["opened"]:
                cur["opened"] = True
                cur["started"] = time.time()  # timer starts when you open it
            webbrowser.open(cur["problem"]["url"])
            return True
        return False

    def check_leetcode(self):
        cur = self.current
        if not cur or cur["kind"] != "leetcode":
            return {"status": "error", "message": "No active LeetCode challenge."}
        s = self.db.settings()
        status, msg = leetcode_api.check_accepted(
            s.get("lc_username", ""), cur["problem"]["slug"],
            int(cur["started"]))
        if status == "accepted":
            return {**self._succeed(), "status": "accepted", "message": msg}
        return {"status": status, "message": msg}

    def manual_verify(self, submission_url):
        """Fallback when auto-verification is unavailable (honor system)."""
        cur = self.current
        if not cur or cur["kind"] != "leetcode":
            return {"correct": False, "message": "No active LeetCode challenge."}
        u = (submission_url or "").strip()
        if cur["problem"]["slug"] not in u or "leetcode.com" not in u:
            return {"correct": False,
                    "message": "Paste the URL of your accepted submission "
                               "for this exact problem."}
        return self._succeed()

    # ------------------------------------------------------------ common --
    def _succeed(self):
        cur = self.current
        seconds = max(0, time.time() - cur["started"])
        xp = challenges.XP["bonus"] if cur["bonus"] else cur["xp"]
        self.db.record_solve(
            cur["kind"],
            cur.get("category") or cur.get("problem", {}).get("slug", ""),
            cur.get("difficulty") or cur.get("problem", {}).get("difficulty", ""),
            xp, seconds, bonus=cur["bonus"])
        self.current = None
        result = {"correct": True, "xp": xp, "seconds": round(seconds),
                  "stats": self.db.stats()}
        if not cur["bonus"]:
            self._unlock()
        return result

    def _unlock(self):
        self.locked = False
        s = self.db.settings()
        apps = s.get("apps") or []
        target = next((a for a in apps
                       if a["name"] == getattr(self, "_pending_app", None)),
                      apps[0] if apps else None)
        if target:
            procwatch.launch(target["path"])
        self.session_watch = True

    def skip_challenge(self):
        return self.get_challenge(bonus=bool(self.current and
                                             self.current.get("bonus")))

    # ---------------------------------------------------------- settings --
    def save_settings(self, s):
        saved = self.db.save_settings(s)
        target = (sys.executable if FROZEN
                  else os.path.join(APP_DIR, "main.py"))
        procwatch.set_startup(saved.get("run_on_startup", True), target)
        return saved

    def browse_exe(self):
        try:
            result = self.window.create_file_dialog(
                webview.OPEN_DIALOG,
                file_types=("Programs (*.exe)", "All files (*.*)"))
            if result:
                path = result[0]
                name = os.path.splitext(os.path.basename(path))[0].title()
                return {"name": name, "path": path,
                        "exe": procwatch.exe_name(path)}
        except Exception:
            pass
        return None

    def lock_now(self):
        self.locked = True
        self.session_watch = False
        return True


def surface_window(window):
    """Bring the gate window to the front from a background thread.

    Only restore() and show() are safe here: they marshal to the UI thread
    via Invoke, and show() also calls Activate(). Never set window.on_top
    from a background thread — pywebview's winforms set_on_top assigns
    TopMost without marshalling, which deadlocks the message loop and
    freezes the app ("Not Responding").
    """
    try:
        window.restore()
        window.show()
    except Exception:
        pass


def watchdog(api):
    absent_since = None
    while True:
        try:
            settings = api.db.settings()
            exes = [a["exe"] for a in settings.get("apps") or []]
            if not exes:
                time.sleep(POLL_SECONDS)
                continue
            running = procwatch.running_exes(exes)

            if api.locked and running:
                for e in running:
                    procwatch.kill(e)
                app = next((a["name"] for a in settings["apps"]
                            if a["exe"] == running[0]), running[0])
                api.intercepted = app
                api._pending_app = app
                if api.window:
                    surface_window(api.window)

            elif not api.locked and api.session_watch:
                if running:
                    absent_since = None
                else:
                    if absent_since is None:
                        absent_since = time.time()
                    elif (time.time() - absent_since >=
                          settings.get("exit_grace_seconds", 30)):
                        api.locked = True
                        api.session_watch = False
                        absent_since = None
        except Exception:
            pass
        time.sleep(POLL_SECONDS)


def main():
    lock = socket.socket()
    try:
        lock.bind(("127.0.0.1", LOCK_PORT))
        lock.listen(1)
    except OSError:
        # Already running — poke the live instance so it re-shows its
        # (possibly hidden) window, then bow out.
        try:
            socket.create_connection(("127.0.0.1", LOCK_PORT), timeout=2).close()
        except OSError:
            pass
        sys.exit(0)

    api = Api()

    def show_on_poke():
        while True:
            try:
                conn, _ = lock.accept()
                conn.close()
                if api.window:
                    surface_window(api.window)
            except Exception:
                pass

    threading.Thread(target=show_on_poke, daemon=True).start()
    api.window = webview.create_window(
        "Steam Gate", os.path.join(APP_DIR, "web", "index.html"),
        js_api=api, width=1040, height=760, min_size=(860, 620),
        background_color="#FFFFFF")

    def on_closing():
        # Closing the window must not kill the watchdog, or the gate would
        # disarm without a solve. Hide instead; the watchdog re-shows the
        # window when a gated app is intercepted. Quit via Task Manager.
        # hide() is deferred: calling it inside the closing handler (on the
        # UI thread, mid-cancel) has no effect.
        threading.Timer(0.2, api.window.hide).start()
        return False  # cancel the close

    api.window.events.closing += on_closing
    threading.Thread(target=watchdog, args=(api,), daemon=True).start()
    webview.start()


if __name__ == "__main__":
    main()
