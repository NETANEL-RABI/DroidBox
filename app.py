import os
import queue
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
JAVA_URLS = [
    "https://aka.ms/download-jdk/microsoft-jdk-17-windows-x64.zip",
    "https://api.adoptium.net/v3/binary/latest/17/ga/windows/x64/jdk/hotspot/normal/eclipse",
]
PACKAGES = ["platform-tools", "emulator", "platforms;android-35", "system-images;android-35;google_apis;x86_64"]

def get_data_dir():
    p = Path(os.environ.get("LOCALAPPDATA", Path.home())) / APP_NAME
    p.mkdir(parents=True, exist_ok=True)
    return p

DATA = get_data_dir()
JAVA_DIR = DATA / "java17"
SDK = DATA / "android-sdk"
TOOLS = SDK / "cmdline-tools" / "latest" / "bin"
SDKMANAGER = TOOLS / "sdkmanager.bat"
AVDMANAGER = TOOLS / "avdmanager.bat"
ADB = SDK / "platform-tools" / "adb.exe"
EMULATOR = SDK / "emulator" / "emulator.exe"
AVD = "DroidBox_API_35"

class DroidBox(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("DroidBox | Android על המחשב")
        self.geometry("900x650")
        self.minsize(760, 540)
        self.configure(bg="#0b1020")
        self.events = queue.Queue()
        self.apk = None
        self.busy = False
        self.build_ui()
        self.after(100, self.drain_events)
        self.refresh_status()
        self.log("ברוך הבא ל-DroidBox. התקן את מנוע Android כדי להתחיל.")

    def build_ui(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("TButton", font=("Segoe UI", 10), padding=9)
        s.configure("TLabel", background="#151f34", foreground="#e8efff", font=("Segoe UI", 10))
        s.configure("Title.TLabel", background="#0b1020", foreground="#62d9ff", font=("Segoe UI", 27, "bold"))
        s.configure("Muted.TLabel", background="#0b1020", foreground="#a7b5cc", font=("Segoe UI", 10))
        s.configure("TProgressbar", troughcolor="#26334b", background="#21b7e8")
        head = tk.Frame(self, bg="#0b1020")
        head.pack(fill="x", padx=28, pady=(24,18))
        ttk.Label(head, text="DroidBox", style="Title.TLabel").pack(anchor="w")
        ttk.Label(head, text="מעבדת Android למחשב Windows", style="Muted.TLabel").pack(anchor="w", pady=(4,0))
        card = tk.Frame(self, bg="#151f34", highlightbackground="#273750", highlightthickness=1)
        card.pack(fill="x", padx=28, pady=(0,16))
        self.status = ttk.Label(card, text="בודק רכיבים…")
        self.status.pack(anchor="w", padx=18, pady=(17,13))
        row = tk.Frame(card, bg="#151f34")
        row.pack(fill="x", padx=12, pady=(0,15))
        ttk.Button(row, text="התקנת מנוע Android", command=self.install_engine).pack(side="left", padx=5)
        ttk.Button(row, text="הפעלת טלפון וירטואלי", command=self.start_emulator).pack(side="left", padx=5)
        ttk.Button(row, text="בחירת APK", command=self.choose_apk).pack(side="left", padx=5)
        ttk.Button(row, text="התקנת APK במכשיר", command=self.install_apk).pack(side="left", padx=5)
        self.selected = tk.Label(self, text="לא נבחר APK", bg="#0b1020", fg="#a7b5cc", font=("Segoe UI",10))
        self.selected.pack(anchor="w", padx=31, pady=(0,9))
        self.progress = ttk.Progressbar(self, mode="indeterminate")
        self.progress.pack(fill="x", padx=28, pady=(0,14))
        tk.Label(self, text="יומן פעילות", bg="#0b1020", fg="#a7b5cc", font=("Segoe UI",10,"bold")).pack(anchor="w", padx=31, pady=(0,6))
        self.console = tk.Text(self, bg="#070b15", fg="#dce8fb", insertbackground="white", relief="flat", font=("Consolas",9), wrap="word", padx=12,pady=10)
        self.console.pack(fill="both", expand=True, padx=28, pady=(0,24))

    def log(self, msg):
        self.events.put(("log", str(msg)))

    def set_status(self, msg):
        self.events.put(("status", msg))

    def set_progress(self, value):
        self.events.put(("progress", max(0, min(100, int(value)))))

    def ask_yes_no(self, prompt):
        waiter = threading.Event()
        result = {}
        self.events.put(("ask_yes_no", (prompt, waiter, result)))
        waiter.wait()
        return bool(result.get("answer", False))

    def download_url(self, url, destination, label):
        request = urllib.request.Request(
            url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) DroidBox/1.0"}
        )
        destination = Path(destination)
        downloaded = 0
        last_percent = -1
        with urllib.request.urlopen(request, timeout=90) as response:
            total = int(response.headers.get("Content-Length") or 0)
            self.events.put(("progress_mode", "determinate" if total > 0 else "indeterminate"))
            with open(destination, "wb") as output:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    output.write(chunk)
                    downloaded += len(chunk)
                    mb = downloaded / (1024 * 1024)
                    if total:
                        percent = min(100, int(downloaded * 100 / total))
                        if percent != last_percent:
                            self.set_progress(percent)
                            last_percent = percent
                        total_mb = total / (1024 * 1024)
                        self.set_status(f"{label}: {percent}% ({mb:.1f} מתוך {total_mb:.1f} MB)")
                    else:
                        self.set_status(f"{label}: הורדו {mb:.1f} MB")
        self.set_progress(100)
        self.log(f"{label}: ההורדה הושלמה ({downloaded / (1024 * 1024):.1f} MB).")
        return destination

    def drain_events(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "log":
                    self.console.insert("end", value + "\n")
                    self.console.see("end")
                elif kind == "status":
                    self.status.config(text=value)
                elif kind == "progress_mode":
                    self.progress.stop()
                    self.progress.configure(mode=value, maximum=100)
                    if value == "indeterminate":
                        self.progress.start(12)
                    else:
                        self.progress["value"] = 0
                elif kind == "progress":
                    self.progress["value"] = value
                elif kind == "ask_yes_no":
                    prompt, waiter, result = value
                    result["answer"] = messagebox.askyesno("DroidBox - אישור אבטחה", prompt)
                    waiter.set()
                elif kind == "done":
                    self.busy = False
                    self.progress.stop()
                    self.progress.configure(mode="indeterminate")
                    self.progress["value"] = 0
                    self.refresh_status()
        except queue.Empty:
            pass
        self.after(100, self.drain_events)

    def refresh_status(self):
        if EMULATOR.exists() and ADB.exists():
            self.status.config(text="מנוע Android מותקן ✓")
        elif SDKMANAGER.exists():
            self.status.config(text="כלי ההתקנה קיימים — נדרשת תמונת Android")
        else:
            self.status.config(text="מנוע Android עדיין לא הותקן")

    def background(self, fn):
        if self.busy:
            return
        self.busy = True
        self.progress.start(12)
        def run():
            try:
                fn()
            except Exception as e:
                self.log("שגיאה: " + str(e))
                self.set_status("הפעולה נכשלה — בדוק את היומן")
            finally:
                self.events.put(("done", None))
        threading.Thread(target=run, daemon=True).start()

    def java_environment(self):
        java_exe = next(JAVA_DIR.glob("*/bin/java.exe"), None) if JAVA_DIR.exists() else None
        if java_exe is None:
            java_exe = JAVA_DIR / "bin" / "java.exe"
        if not java_exe.exists():
            raise RuntimeError("Java 17 לא הותקן. הפעל שוב את התקנת מנוע Android.")
        env = os.environ.copy()
        env["JAVA_HOME"] = str(java_exe.parent.parent)
        env["PATH"] = str(java_exe.parent) + os.pathsep + env.get("PATH", "")
        # Prefer Windows' installed root certificates and system proxy settings.
        java_options = env.get("JAVA_TOOL_OPTIONS", "").strip()
        java_options += " -Djavax.net.ssl.trustStoreType=Windows-ROOT -Djava.net.useSystemProxies=true"
        env["JAVA_TOOL_OPTIONS"] = java_options.strip()
        return env

    def ensure_java17(self):
        existing = next(JAVA_DIR.glob("*/bin/java.exe"), None) if JAVA_DIR.exists() else None
        if existing and existing.exists():
            self.log("Java 17 של DroidBox כבר מותקן.")
            return
        self.set_status("מוריד Java 17 באופן אוטומטי…")
        self.log("לא נמצאה סביבת Java 17 פנימית. מוריד JDK 17 ממיקרוסופט, עם מקור גיבוי רשמי…")
        JAVA_DIR.mkdir(parents=True, exist_ok=True)
        archive = DATA / "jdk17-download.zip"
        temp = DATA / "java-extract"
        download_errors = []
        downloaded = False
        for source_url in JAVA_URLS:
            try:
                self.log("מנסה להוריד Java 17 ממקור רשמי: " + source_url)
                self.download_url(source_url, archive, "מוריד Java 17")
                with zipfile.ZipFile(archive) as check_zip:
                    bad_file = check_zip.testzip()
                    if bad_file:
                        raise RuntimeError("קובץ ZIP פגום: " + bad_file)
                downloaded = True
                break
            except Exception as download_error:
                download_errors.append(str(download_error))
                archive.unlink(missing_ok=True)
                self.log("מקור ההורדה לא עבד: " + str(download_error))
        if not downloaded:
            raise RuntimeError("לא ניתן להוריד Java 17. ייתכן שסינון האינטרנט חוסם את שרתי ההורדה. פרטים: " + " | ".join(download_errors))
        if temp.exists():
            shutil.rmtree(temp)
        temp.mkdir()
        with zipfile.ZipFile(archive) as z:
            z.extractall(temp)
        java_exe = next(temp.glob("*/bin/java.exe"), None)
        if java_exe is None:
            raise RuntimeError("קובץ ההורדה של Java 17 אינו תקין.")
        source_dir = java_exe.parent.parent
        target_dir = JAVA_DIR / source_dir.name
        if target_dir.exists():
            shutil.rmtree(target_dir)
        shutil.move(str(source_dir), str(target_dir))
        archive.unlink(missing_ok=True)
        shutil.rmtree(temp, ignore_errors=True)
        self.log("Java 17 הותקן בהצלחה בתוך DroidBox.")

    def command(self, args, input_text=None):
        args = [str(x) for x in args]
        self.log("$ " + subprocess.list2cmdline(args))
        env = self.java_environment() if args and Path(args[0]).name.lower() in ("sdkmanager.bat", "avdmanager.bat") else None
        p = subprocess.Popen(
            args, stdin=subprocess.PIPE if input_text is not None else subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
            env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )
        if input_text is not None and p.stdin:
            p.stdin.write(input_text)
            p.stdin.close()
        output_lines = []
        current_line = []
        while True:
            char = p.stdout.read(1)
            if char == "":
                break
            if char in ("\r", "\n"):
                if current_line:
                    line = "".join(current_line).strip()
                    if line:
                        output_lines.append(line)
                        self.log(line)
                    current_line = []
            else:
                current_line.append(char)
        if current_line:
            line = "".join(current_line).strip()
            if line:
                output_lines.append(line)
                self.log(line)
        return_code = p.wait()
        output = "\n".join(output_lines)
        if return_code:
            raise RuntimeError("הפקודה נכשלה (קוד " + str(return_code) + ")")
        return output

    def install_engine(self):
        def task():
            self.set_status("מכין את סביבת Java 17…")
            self.ensure_java17()
            self.set_status("מוריד ומתקין את מנוע Android…")
            SDK.mkdir(parents=True, exist_ok=True)
            if not SDKMANAGER.exists():
                archive = DATA / "android-commandline-tools.zip"
                temp = DATA / "sdk-extract"
                self.log("מוריד Android Command-line Tools מהשרת הרשמי של Google…")
                self.download_url(SDK_URL, archive, "מוריד Android Command-line Tools")
                if temp.exists():
                    shutil.rmtree(temp)
                temp.mkdir()
                with zipfile.ZipFile(archive) as z:
                    z.extractall(temp)
                dest = SDK / "cmdline-tools" / "latest"
                dest.parent.mkdir(parents=True, exist_ok=True)
                if dest.exists():
                    shutil.rmtree(dest)
                shutil.move(str(temp / "cmdline-tools"), str(dest))
                archive.unlink(missing_ok=True)
                shutil.rmtree(temp, ignore_errors=True)
            self.log("מתקין ADB, Android Emulator ותמונת Android 35. ההורדה עשויה להיות גדולה.")
            sdk_args = [SDKMANAGER, f"--sdk_root={SDK}", *PACKAGES]
            try:
                self.log("ניסיון התקנה ראשון דרך HTTPS (חיבור מאובטח)…")
                self.command(sdk_args, input_text="y\n" * 50)
            except RuntimeError as https_error:
                self.log("ההתקנה דרך HTTPS נכשלה. ייתכן שיש בעיית Proxy, תעודה או סינון רשת.")
                approved = self.ask_yes_no(
                    "החיבור המאובטח (HTTPS) למאגר Google נכשל. אפשר לנסות שוב דרך HTTP, "
                    "אך החיבור הזה אינו מוצפן ועלול להיות חשוף לשינוי בדרך. "
                    "להמשיך בניסיון פחות מאובטח? מומלץ לבחור 'לא' ברשת ציבורית או לא מוכרת."
                )
                if not approved:
                    raise RuntimeError(
                        "הניסיון דרך HTTP בוטל. אפשר לבדוק את הגדרות הסינון/Proxy או לאשר גישה ל-dl.google.com. "
                        f"פרטי כשל HTTPS: {https_error}"
                    )
                self.log("המשתמש אישר ניסיון HTTP חד-פעמי.")
                try:
                    self.command([SDKMANAGER, "--no_https", f"--sdk_root={SDK}", *PACKAGES],
                                 input_text="y\n" * 50)
                except RuntimeError as http_error:
                    raise RuntimeError(
                        "התקנת חבילות Android נכשלה גם דרך HTTPS וגם דרך HTTP. "
                        "ייתכן שהרשת חוסמת את מאגר Google או דורשת אישור/Proxy. "
                        f"HTTPS: {https_error}; HTTP: {http_error}"
                    )
            avds = self.command([AVDMANAGER, "list", "avd"])
            if AVD not in avds:
                self.command([AVDMANAGER,"create","avd","-n",AVD,"-k","system-images;android-35;google_apis;x86_64","-d","pixel_6"], input_text="no\n")
            self.set_status("מנוע Android מוכן ✓")
            self.log("ההתקנה הושלמה.")
        self.background(task)

    def start_emulator(self):
        def task():
            if not EMULATOR.exists():
                raise RuntimeError("התקן תחילה את מנוע Android")
            self.set_status("מפעיל טלפון וירטואלי…")
            subprocess.Popen([str(EMULATOR),"-avd",AVD,"-no-snapshot-save"], cwd=str(SDK/"emulator"),
                             creationflags=getattr(subprocess,"CREATE_NEW_PROCESS_GROUP",0))
            self.log("האימולטור נפתח בחלון נפרד. אתחול ראשון עשוי להימשך כמה דקות.")
            self.set_status("האימולטור הופעל")
        self.background(task)

    def choose_apk(self):
        path = filedialog.askopenfilename(title="בחירת קובץ APK", filetypes=[("Android APK","*.apk")])
        if path:
            self.apk = Path(path)
            self.selected.config(text="APK נבחר: " + self.apk.name, fg="#62d9ff")
            self.log("נבחר קובץ: " + str(self.apk))

    def install_apk(self):
        if not self.apk:
            messagebox.showinfo("DroidBox","בחר תחילה קובץ APK.")
            return
        if not self.apk.is_file():
            messagebox.showerror("DroidBox","קובץ ה-APK לא נמצא.")
            return
        def task():
            if not ADB.exists():
                raise RuntimeError("מנוע Android לא מותקן")
            self.set_status("ממתין למכשיר ומתקין APK…")
            self.command([ADB,"start-server"])
            self.command([ADB,"wait-for-device"])
            self.command([ADB,"install","-r",self.apk])
            self.log("התקנת ה-APK הושלמה בהצלחה.")
            self.set_status("האפליקציה הותקנה בהצלחה ✓")
        self.background(task)

if __name__ == "__main__":
    DroidBox().mainloop()
