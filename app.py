import os
import sys
import shutil
import subprocess
import threading
import urllib.request
import zipfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

APP_NAME = "DroidBox"
SDK_URL = "https://dl.google.com/android/repository/commandlinetools-win-11076708_latest.zip"
COMPONENTS = [
    "platform-tools",
    "emulator",
    "platforms;android-35",
    "system-images;android-35;google_apis;x86_64",
]

def app_data():
    root = Path(os.environ.get("LOCALAPPDATA", Path.home())) / APP_NAME
    root.mkdir(parents=True, exist_ok=True)
    return root

SDK = app_data() / "android-sdk"
TOOLS = SDK / "cmdline-tools" / "latest" / "bin"
ADB = SDK / "platform-tools" / "adb.exe"
EMULATOR = SDK / "emulator" / "emulator.exe"
AVDMANAGER = TOOLS / "avdmanager.bat"
SDKMANAGER = TOOLS / "sdkmanager.bat"

class DroidBox(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("DroidBox — Android Emulator")
        self.geometry("760x560")
        self.minsize(680, 500)
        self.configure(bg="#101827")
        self.apk = None
        self.busy = False
        self._ui()
        self.log("ברוך הבא ל-DroidBox. התקן תחילה את מנוע Android.")

    def _ui(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TButton", font=("Segoe UI", 11), padding=10)
        style.configure("TLabel", background="#101827", foreground="#e8eef8", font=("Segoe UI", 11))
        style.configure("Title.TLabel", font=("Segoe UI", 24, "bold"), foreground="#65d6ff")
        style.configure("Sub.TLabel", foreground="#aab8cc")
        style.configure("TProgressbar", troughcolor="#263449", background="#38bdf8")
        header = tk.Frame(self, bg="#101827")
        header.pack(fill="x", padx=26, pady=(22, 12))
        ttk.Label(header, text="DroidBox", style="Title.TLabel").pack(anchor="w")
        ttk.Label(header, text="סביבת Android למחשב Windows", style="Sub.TLabel").pack(anchor="w", pady=(3,0))
        panel = tk.Frame(self, bg="#19263a", padx=18, pady=18)
        panel.pack(fill="x", padx=26, pady=10)
        self.status = ttk.Label(panel, text="מנוע Android עדיין לא הותקן")
        self.status.pack(anchor="w", pady=(0,12))
        buttons = tk.Frame(panel, bg="#19263a")
        buttons.pack(fill="x")
        ttk.Button(buttons, text="התקנת מנוע Android", command=self.install_engine).pack(side="left", padx=(0,8))
        ttk.Button(buttons, text="הפעלת האימולטור", command=self.start_emulator).pack(side="left", padx=8)
        ttk.Button(buttons, text="בחירת קובץ APK", command=self.choose_apk).pack(side="left", padx=8)
        ttk.Button(buttons, text="התקנת APK", command=self.install_apk).pack(side="left", padx=8)
        self.progress = ttk.Progressbar(self, mode="indeterminate")
        self.progress.pack(fill="x", padx=26, pady=(12,8))
        ttk.Label(self, text="יומן פעילות", style="Sub.TLabel").pack(anchor="w", padx=28, pady=(8,4))
        self.output = tk.Text(self, bg="#0b1220", fg="#d6e2f0", insertbackground="white",
                              relief="flat", font=("Consolas", 10), wrap="word")
        self.output.pack(fill="both", expand=True, padx=26, pady=(0,20))
        self.protocol("WM_DELETE_WINDOW", self.destroy)

    def log(self, msg):
        self.after(0, lambda: (self.output.insert("end", msg + "\n"), self.output.see("end")))

    def set_status(self, msg):
        self.after(0, lambda: self.status.config(text=msg))

    def run_bg(self, fn):
        if self.busy:
            return
        self.busy = True
        self.progress.start(10)
        def worker():
            try:
                fn()
            except Exception as e:
                self.log("שגיאה: " + str(e))
                self.set_status("הפעולה נכשלה — בדוק את היומן")
            finally:
                self.busy = False
                self.after(0, self.progress.stop)
        threading.Thread(target=worker, daemon=True).start()

    def run_cmd(self, args, input_text=None):
        self.log("$ " + " ".join(map(str,args)))
        p = subprocess.run(list(map(str,args)), input=input_text, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if p.stdout:
            self.log(p.stdout.strip())
        if p.returncode:
            raise RuntimeError("הפקודה הסתיימה בקוד " + str(p.returncode))
        return p.stdout

    def install_engine(self):
        def task():
            self.set_status("מוריד ומתקין את מנוע Android…")
            SDK.mkdir(parents=True, exist_ok=True)
            archive = app_data() / "android-commandline-tools.zip"
            if not SDKMANAGER.exists():
                self.log("מוריד כלי Android רשמיים מ-Google (הורדה ראשונית)…")
                urllib.request.urlretrieve(SDK_URL, archive)
                temp = app_data() / "sdk-extract"
                if temp.exists(): shutil.rmtree(temp)
                temp.mkdir()
                with zipfile.ZipFile(archive) as z: z.extractall(temp)
                dest = SDK / "cmdline-tools" / "latest"
                dest.parent.mkdir(parents=True, exist_ok=True)
                if dest.exists(): shutil.rmtree(dest)
                shutil.move(str(temp / "cmdline-tools"), str(dest))
                archive.unlink(missing_ok=True)
                shutil.rmtree(temp, ignore_errors=True)
            self.log("מאשר רישיונות SDK ומתקין רכיבים. ההורדה עשויה להיות גדולה.")
            self.run_cmd([SDKMANAGER, f"--sdk_root={SDK}", "--licenses"], input_text=("y\n" * 30))
            self.run_cmd([SDKMANAGER, f"--sdk_root={SDK}", *COMPONENTS], input_text=("y\n" * 30))
            avd = app_data() / "avd-created.flag"
            if not avd.exists():
                self.run_cmd([AVDMANAGER, "create", "avd", "-n", "DroidBox_API_35",
                              "-k", "system-images;android-35;google_apis;x86_64", "-d", "pixel_6"],
                             input_text="no\n")
                avd.write_text("created")
            self.set_status("מנוע Android מותקן ומוכן")
            self.log("ההתקנה הושלמה. אפשר להפעיל את האימולטור.")
        self.run_bg(task)

    def start_emulator(self):
        def task():
            if not EMULATOR.exists():
                raise RuntimeError("יש להתקין קודם את מנוע Android")
            self.set_status("מפעיל מכשיר Android וירטואלי…")
            subprocess.Popen([str(EMULATOR), "-avd", "DroidBox_API_35", "-no-snapshot-save"],
                             creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
            self.log("האימולטור הופעל בחלון נפרד. אתחול ראשון עשוי לקחת זמן.")
            self.set_status("האימולטור מופעל")
        self.run_bg(task)

    def choose_apk(self):
        path = filedialog.askopenfilename(title="בחר קובץ APK", filetypes=[("Android APK","*.apk")])
        if path:
            self.apk = path
            self.log("נבחר APK: " + path)

    def install_apk(self):
        def task():
            if not self.apk:
                self.after(0, lambda: messagebox.showinfo("DroidBox", "בחר תחילה קובץ APK"))
                return
            if not ADB.exists():
                raise RuntimeError("מנוע Android לא מותקן")
            self.set_status("מתקין APK…")
            self.run_cmd([ADB, "wait-for-device"])
            self.run_cmd([ADB, "install", "-r", self.apk])
            self.set_status("ה-APK הותקן בהצלחה")
        self.run_bg(task)

if __name__ == "__main__":
    DroidBox().mainloop()
