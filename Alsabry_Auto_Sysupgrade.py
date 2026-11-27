import os
import re
import queue
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox
import urllib.request
import winsound
import requests

APP_TITLE = "Alsabry Auto Sysupgrade for OpenWrt"
NAVY = "#082b59"
BLUE = "#0b63b6"
BG = "#edf4fc"
GREEN = "#159447"
RED = "#cf3038"


class ModemFlasherApp:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("900x760")
        self.root.minsize(820, 700)
        self.root.configure(bg=BG)
        self.is_running = False
        self.ui_queue = queue.Queue()
        self.success_count = 0
        self.fail_count = 0
        self._build_ui()
        self.root.after(100, self.process_ui_queue)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_ui(self):
        header = tk.Frame(self.root, bg=NAVY, height=118)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="◉  ALSABRY AUTO SYSUPGRADE", bg=NAVY, fg="white",
                 font=("Segoe UI", 23, "bold")).pack(anchor="e", padx=24, pady=(18, 0))
        tk.Label(header, text="for OpenWrt",
                 bg=NAVY, fg="#7dd3fc", font=("Segoe UI", 12, "bold")).pack(anchor="e", padx=26, pady=5)

        body = tk.Frame(self.root, bg=BG, padx=22, pady=16)
        body.pack(fill="both", expand=True)
        form = tk.LabelFrame(body, text=" إعدادات الجهاز وملف التحديث ", bg="white", fg=NAVY,
                             font=("Segoe UI", 12, "bold"), padx=16, pady=12, bd=1, relief="solid")
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)
        self.ip_entry = self._field(form, "عنوان IP المودم", 0, "192.168.1.21")
        self.user_entry = self._field(form, "اسم المستخدم", 1, "root")
        self.pass_entry = self._field(form, "كلمة المرور (اتركها فارغة إذا لم توجد)", 2, "", show="*")
        tk.Label(form, text="ملف التحديث (BIN / IMG)", bg="white", fg="#26364a",
                 font=("Segoe UI", 10, "bold")).grid(row=3, column=2, sticky="e", padx=8, pady=7)
        self.file_path_var = tk.StringVar()
        self.file_entry = tk.Entry(form, textvariable=self.file_path_var, font=("Segoe UI", 10),
                                   justify="left", relief="solid", bd=1)
        self.file_entry.grid(row=3, column=1, sticky="ew", padx=8, pady=7, ipady=7)
        tk.Button(form, text="اختيار ملف...", command=self.browse_file, bg="#dceafa", fg=NAVY,
                  font=("Segoe UI", 10, "bold"), relief="flat", padx=12).grid(row=3, column=0, padx=8, pady=7)

        actions = tk.Frame(body, bg=BG)
        actions.pack(fill="x", pady=14)
        self.btn_start = tk.Button(actions, text="▶  اتصال وبدء العمل", command=self.start_process,
                                   bg=GREEN, fg="white", activebackground="#11783a", relief="flat",
                                   font=("Segoe UI", 13, "bold"), padx=18, pady=12)
        self.btn_start.pack(side="right", fill="x", expand=True, padx=(8, 0))
        self.btn_stop = tk.Button(actions, text="■  إيقاف البرنامج", command=self.stop_process,
                                  bg=RED, fg="white", activebackground="#a9232a", relief="flat",
                                  font=("Segoe UI", 13, "bold"), padx=18, pady=12, state="disabled")
        self.btn_stop.pack(side="left", fill="x", expand=True, padx=(0, 8))

        stats = tk.Frame(body, bg=BG)
        stats.pack(fill="x", pady=(0, 12))
        self.status_label = tk.Label(stats, text="● في انتظار البدء", bg="#dceafa", fg=NAVY,
                                     anchor="e", font=("Segoe UI", 11, "bold"), padx=12, pady=10)
        self.status_label.pack(fill="x")
        counts = tk.Frame(stats, bg=BG)
        counts.pack(fill="x", pady=(8, 0))
        self.success_label = tk.Label(counts, text="الأجهزة التي بدأ تحديثها: 0", bg="#e1f5e8", fg="#126b35",
                                      font=("Segoe UI", 10, "bold"), padx=12, pady=7)
        self.success_label.pack(side="right", padx=(5, 0))
        self.fail_label = tk.Label(counts, text="عمليات تحتاج مراجعة: 0", bg="#fde8e8", fg="#a3222b",
                                   font=("Segoe UI", 10, "bold"), padx=12, pady=7)
        self.fail_label.pack(side="right")

        log_frame = tk.LabelFrame(body, text=" سجل العمليات ", bg="white", fg=NAVY,
                                  font=("Segoe UI", 12, "bold"), padx=10, pady=10, bd=1, relief="solid")
        log_frame.pack(fill="both", expand=True)
        self.log = tk.Text(log_frame, height=12, wrap="word", state="disabled", bg="#fbfdff",
                           fg="#24364b", font=("Segoe UI", 10), relief="flat", padx=10, pady=8)
        self.log.pack(side="left", fill="both", expand=True)
        scroll = tk.Scrollbar(log_frame, command=self.log.yview)
        scroll.pack(side="right", fill="y")
        self.log.configure(yscrollcommand=scroll.set)
        tk.Label(body, text="تم تصميمه وتطويره بواسطة المهندس Abdullah Alsabry",
                 bg=BG, fg=NAVY, font=("Segoe UI", 10, "bold")).pack(pady=(12, 0))
        self.add_log("البرنامج جاهز. اختر ملف التحديث ثم اضغط اتصال وبدء العمل.")

    def _field(self, parent, label, row, default, show=None):
        tk.Label(parent, text=label, bg="white", fg="#26364a", font=("Segoe UI", 10, "bold")).grid(
            row=row, column=2, sticky="e", padx=8, pady=7)
        entry = tk.Entry(parent, font=("Segoe UI", 11), justify="center", relief="solid", bd=1, show=show or "")
        entry.grid(row=row, column=0, columnspan=2, sticky="ew", padx=8, pady=7, ipady=7)
        if default:
            entry.insert(0, default)
        return entry

    def add_log(self, text):
        self.ui_queue.put(("log", text))

    def process_ui_queue(self):
        try:
            while True:
                item = self.ui_queue.get_nowait()
                kind = item[0]
                if kind == "status":
                    _, text, color = item
                    self.status_label.config(text="● " + text, fg=color)
                elif kind == "log":
                    self.log.configure(state="normal")
                    self.log.insert("end", time.strftime("[%H:%M:%S] ") + item[1] + "\n")
                    self.log.see("end")
                    self.log.configure(state="disabled")
                elif kind == "counts":
                    self.success_count, self.fail_count = item[1], item[2]
                    self.success_label.config(text=f"الأجهزة التي بدأ تحديثها: {self.success_count}")
                    self.fail_label.config(text=f"عمليات تحتاج مراجعة: {self.fail_count}")
                elif kind == "finished":
                    self.btn_start.config(state="normal")
                    self.btn_stop.config(state="disabled")
        except queue.Empty:
            pass
        if self.root.winfo_exists():
            self.root.after(100, self.process_ui_queue)

    def update_status(self, text, color=BLUE):
        self.ui_queue.put(("status", text, color))
        self.add_log(text)

    def browse_file(self):
        filename = filedialog.askopenfilename(title="اختر ملف التحديث",
            filetypes=[("Firmware files", "*.bin *.img"), ("All files", "*.*")])
        if filename:
            self.file_path_var.set(filename)

    def play_success_sound(self):
        try:
            winsound.Beep(1000, 250)
            winsound.Beep(1450, 400)
        except Exception:
            pass

    def check_device_online(self, ip):
        try:
            urllib.request.urlopen(f"http://{ip}", timeout=2)
            return True
        except Exception:
            return False

    def start_process(self):
        ip, firmware = self.ip_entry.get().strip(), self.file_path_var.get().strip()
        if not ip:
            messagebox.showerror("خطأ", "يرجى إدخال عنوان IP المودم.")
            return
        if not firmware or not os.path.isfile(firmware):
            messagebox.showerror("خطأ", "يرجى اختيار ملف تحديث صحيح.")
            return
        self.worker_config = {
            "ip": ip,
            "username": self.user_entry.get().strip(),
            "password": self.pass_entry.get(),
            "firmware_path": firmware,
        }
        self.is_running = True
        self.btn_start.config(state="disabled")
        self.btn_stop.config(state="normal")
        threading.Thread(target=self.worker_loop, daemon=True).start()

    def stop_process(self):
        self.is_running = False
        self.update_status("تم طلب إيقاف البحث. لن يتم بدء دورة جهاز جديدة.", RED)
        self.btn_stop.config(state="disabled")

    def on_close(self):
        self.is_running = False
        self.root.destroy()

    @staticmethod
    def extract_token(html_text):
        match = re.search(r'name=["\']token["\']\s+value=["\']([a-fA-F0-9]+)["\']', html_text)
        if not match:
            match = re.search(r'"token"\s*:\s*"([a-fA-F0-9]+)"', html_text)
        return match.group(1) if match else ""

    def worker_loop(self):
        config = self.worker_config
        ip = config["ip"]
        username = config["username"]
        password = config["password"]
        firmware_path = config["firmware_path"]
        base_url = f"http://{ip}"
        try:
            while self.is_running:
                self.update_status(f"جاري البحث عن الجهاز على {ip}...", "#b66a00")
                while self.is_running and not self.check_device_online(ip):
                    time.sleep(1)
                if not self.is_running:
                    break
                self.update_status("تم الوصول إلى واجهة الجهاز. جاري محاولة تسجيل الدخول...", GREEN)
                try:
                    session = requests.Session()
                    login_url = f"{base_url}/cgi-bin/luci/"
                    session.post(login_url, data={"luci_username": username, "luci_password": password}, timeout=10)
                    flash_url = f"{base_url}/cgi-bin/luci/admin/system/flash"
                    resp = session.get(flash_url, timeout=10)
                    if resp.status_code != 200 or "login" in resp.url.lower() or "luci_password" in resp.text:
                        raise RuntimeError("لم يتم التحقق من تسجيل الدخول أو الوصول إلى صفحة التحديث")
                    token = self.extract_token(resp.text)
                    if not token:
                        raise RuntimeError("لم يتم العثور على رمز الحماية Token في صفحة التحديث")
                    self.update_status("جاري رفع ملف التحديث وفحصه...", BLUE)
                    with open(firmware_path, "rb") as fw:
                        files = {"image": (os.path.basename(firmware_path), fw, "application/octet-stream")}
                        upload_resp = session.post(flash_url, files=files, data={"token": token, "step": "1"}, timeout=120)
                    new_token = self.extract_token(upload_resp.text) or token
                    if upload_resp.status_code != 200 or "login" in upload_resp.url.lower():
                        raise RuntimeError("فشل رفع الملف أو انتهت جلسة الدخول")
                    self.update_status("تم إرسال الملف. جاري إرسال أمر التأكيد دون حفظ الإعدادات...", BLUE)
                    confirm_resp = session.post(flash_url, data={"token": new_token, "step": "2"}, timeout=30)
                    body = confirm_resp.text.lower()
                    positive_markers = ("flashing now", "system is flashing", "upgrade in progress", "firmware upgrade in progress")
                    if confirm_resp.status_code == 200 and any(marker in body for marker in positive_markers):
                        self.success_count += 1
                        self.ui_queue.put(("counts", self.success_count, self.fail_count))
                        self.update_status("ظهرت علامة بدء التفليش في رد الجهاز. افصل الجهاز وانتظر إعادة تشغيله.", GREEN)
                        self.play_success_sound()
                        wait_seconds = 3
                    elif confirm_resp.status_code == 200:
                        self.fail_count += 1
                        self.ui_queue.put(("counts", self.success_count, self.fail_count))
                        self.update_status("تم إرسال التأكيد لكن لم يظهر دليل واضح على بدء التفليش. لن نعيد إرسال أمر التحديث تلقائيًا؛ افحص الجهاز يدويًا قبل المتابعة.", "#a35b00")
                        wait_seconds = 30
                    else:
                        raise RuntimeError(f"رد غير متوقع من الجهاز: HTTP {confirm_resp.status_code}")
                    for left in range(wait_seconds, 0, -1):
                        if not self.is_running:
                            break
                        self.update_status(f"انتظار {left} ثانية قبل البحث عن الجهاز التالي...", GREEN if wait_seconds == 10 else "#a35b00")
                        time.sleep(1)
                except Exception as exc:
                    self.fail_count += 1
                    self.ui_queue.put(("counts", self.success_count, self.fail_count))
                    self.update_status(f"تعذر إكمال العملية: {exc}. ستتم إعادة المحاولة بعد ثانيتين.", RED)
                    time.sleep(2)
        finally:
            self.update_status("توقف البرنامج.", RED)
            self.ui_queue.put(("finished",))


if __name__ == "__main__":
    root = tk.Tk()
    app = ModemFlasherApp(root)
    root.mainloop()
