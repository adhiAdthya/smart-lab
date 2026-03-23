"""
SmartLab Client Agent
=====================
Monitors running apps on a student machine and:
- Kills blocked apps using `taskkill /F` (works on all Windows app types)
- Sends activity logs to the server (visible on tutor live monitor)
- Provides a Help button (Tkinter popup)

Usage:
    python agent.py --server http://localhost:5000 --lab-id 1 --checkin-id <id>

    To find your checkin_id, visit:
    http://localhost:5000/api/active-checkins/1
"""

import argparse
import time
import subprocess
import threading
import requests
import psutil
import tkinter as tk
from tkinter import simpledialog, messagebox

# ---- Argument parsing ----
parser = argparse.ArgumentParser(description="SmartLab Client Agent")
parser.add_argument("--server", default="http://localhost:5000", help="Server base URL")
parser.add_argument("--checkin-id", type=int, default=None, help="CheckIn ID")
parser.add_argument("--lab-id", type=int, required=True, help="Lab ID")
args = parser.parse_args()

SERVER = args.server.rstrip("/")
CHECKIN_ID = args.checkin_id
LAB_ID = args.lab_id
POLL_INTERVAL = 5  # seconds


# ---- Kill a process by name using taskkill (works on Store apps too) ----
def kill_app(app_name):
    """Use Windows taskkill /F /IM which works on all app types including Store apps."""
    try:
        result = subprocess.run(
            ["taskkill", "/F", "/IM", app_name],
            capture_output=True, text=True
        )
        if result.returncode == 0 or "SUCCESS" in result.stdout.upper():
            print(f"[KILLED] {app_name} via taskkill")
            return True
        else:
            # Also try by process iteration (for processes with spaces/different names)
            for proc in psutil.process_iter(["pid", "name"]):
                try:
                    if proc.info["name"].lower() == app_name.lower():
                        proc.kill()
                        print(f"[KILLED] {app_name} via psutil (pid={proc.pid})")
                        return True
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            print(f"[WARN] Could not kill {app_name}: {result.stderr.strip()}")
            return False
    except Exception as e:
        print(f"[ERROR] taskkill failed for {app_name}: {e}")
        return False


# ---- Fetch config from server ----
def fetch_config():
    try:
        resp = requests.get(f"{SERVER}/api/session-config/{LAB_ID}", timeout=5)
        if resp.ok:
            data = resp.json()
            blocklist = [app.lower() for app in data.get("blocklist", [])]
            print(f"[INFO] Blocklist: {blocklist}")
            return blocklist, data.get("session_id")
    except Exception as e:
        print(f"[WARN] Could not fetch config: {e}")
    return [], None


# ---- Send log to server ----
def send_log(log_type, content):
    if CHECKIN_ID is None:
        print(f"[LOCAL] [{log_type}] {content}")
        return
    try:
        resp = requests.post(
            f"{SERVER}/api/log",
            json={"checkin_id": CHECKIN_ID, "log_type": log_type, "content": content},
            timeout=5,
        )
        if resp.ok:
            print(f"[SENT] [{log_type}] {content}")
        else:
            print(f"[WARN] Server rejected log: {resp.status_code} — {resp.text[:100]}")
    except Exception as e:
        print(f"[WARN] Log send failed: {e}")


# ---- Send help request ----
def send_help(question):
    if CHECKIN_ID is None:
        print(f"[LOCAL] HELP: {question}")
        messagebox.showinfo("SmartLab", "Help request noted!\n(No --checkin-id — not sent to server)")
        return
    try:
        resp = requests.post(
            f"{SERVER}/api/help",
            json={"checkin_id": CHECKIN_ID, "query": question},
            timeout=5,
        )
        if resp.ok:
            messagebox.showinfo("SmartLab", "✅ Help request sent to your tutor!")
        else:
            messagebox.showerror("SmartLab", f"Failed: {resp.text}")
    except Exception as e:
        messagebox.showerror("SmartLab", f"Error: {e}")


# ---- Get all currently running process names ----
def get_running_names():
    names = set()
    for proc in psutil.process_iter(["name"]):
        try:
            name = proc.info["name"]
            if name:
                names.add(name.lower())
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return names


# ---- App monitoring thread ----
def monitor_apps(blocklist_ref):
    first_run = True
    prev_names = set()

    while True:
        try:
            current_blocked = set(blocklist_ref[0])
            current_names = get_running_names()

            if first_run:
                # On first run, skip logging all existing processes as "new"
                # but still kill any blocked ones that are already running
                print(f"[INFO] First scan: {len(current_names)} processes running")
                first_run = False
            else:
                # Log newly opened apps (not blocked)
                new_apps = current_names - prev_names
                for app in new_apps:
                    if app not in current_blocked:
                        print(f"[APP_OPEN] {app}")
                        send_log("app_open", app)

            # Kill ALL blocked apps running right now
            for blocked_app in current_blocked:
                if blocked_app in current_names:
                    print(f"[BLOCKING] {blocked_app} found — killing...")
                    killed = kill_app(blocked_app)
                    if killed:
                        send_log("app_blocked", f"Blocked and killed: {blocked_app}")
                        threading.Thread(
                            target=lambda a=blocked_app: messagebox.showwarning(
                                "SmartLab — App Blocked",
                                f"⛔  '{a}' is NOT allowed in this lab!\n\nIt has been closed automatically."
                            ),
                            daemon=True,
                        ).start()

            prev_names = current_names

        except Exception as e:
            print(f"[ERROR] Monitor error: {e}")

        time.sleep(POLL_INTERVAL)


# ---- Blocklist refresh (every 30s) ----
def refresh_blocklist(blocklist_ref):
    while True:
        time.sleep(30)
        bl, _ = fetch_config()
        if bl:
            blocklist_ref[0] = bl
            print(f"[INFO] Blocklist refreshed: {bl}")


# ---- Tkinter Help Button UI ----
def launch_help_button():
    root = tk.Tk()
    root.title("SmartLab Agent")
    root.geometry("340x190")
    root.configure(bg="#1a1d27")
    root.resizable(False, False)

    tk.Label(root, text="🔬 SmartLab Monitor",
             bg="#1a1d27", fg="#e9ecf3", font=("Arial", 13, "bold")).pack(pady=(18, 2))

    tk.Label(root, text=f"Lab: {LAB_ID}  |  Check-in: {CHECKIN_ID or 'Demo (no server write)'}",
             bg="#1a1d27", fg="#8892a4", font=("Arial", 9)).pack()

    bl_label = tk.Label(root, text=f"🔴 Monitoring active — checking every {POLL_INTERVAL}s",
                        bg="#1a1d27", fg="#545e72", font=("Arial", 8))
    bl_label.pack(pady=(4, 0))

    def show_help():
        q = simpledialog.askstring("Request Help", "Describe your question:", parent=root)
        if q and q.strip():
            send_help(q.strip())

    tk.Button(
        root,
        text="🆘  Request Help from Tutor",
        command=show_help,
        bg="#6c63ff", fg="white",
        activebackground="#574fd6", activeforeground="white",
        font=("Arial", 11, "bold"),
        relief="flat", cursor="hand2",
        padx=16, pady=10,
    ).pack(pady=18, ipadx=10)

    root.mainloop()


# ---- Main ----
def main():
    print("=" * 50)
    print("  SmartLab Client Agent")
    print("=" * 50)
    print(f"  Server    : {SERVER}")
    print(f"  Lab ID    : {LAB_ID}")
    print(f"  CheckIn   : {CHECKIN_ID or 'Not set (terminal only)'}")
    if CHECKIN_ID is None:
        print("\n  [!] No --checkin-id — logs won't appear on tutor monitor.")
        print(f"  [!] Visit {SERVER}/api/active-checkins/{LAB_ID} to find your ID.\n")
    print("=" * 50)

    bl, _ = fetch_config()
    blocklist_ref = [bl]

    threading.Thread(target=monitor_apps, args=(blocklist_ref,), daemon=True).start()
    threading.Thread(target=refresh_blocklist, args=(blocklist_ref,), daemon=True).start()

    print("[INFO] Monitor running. Opening help UI...")
    launch_help_button()


if __name__ == "__main__":
    main()
