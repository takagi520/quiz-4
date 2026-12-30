import re
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText
import webbrowser

from bs4 import BeautifulSoup
import requests

URL = "https://docs.python.org/zh-tw/3.12/tutorial/index.html"
DEFAULT_COUNT = 5
REQUEST_TIMEOUT = 5


def fetch_html(url: str, timeout: int = REQUEST_TIMEOUT) -> str:
    """下載指定網址的網頁內容並回傳 UTF-8 HTML 字串。"""
    response = requests.get(url, timeout=timeout)
    response.raise_for_status()
    # 指定 UTF-8 編碼，避免繁體中文頁面解碼錯誤
    response.encoding = "utf-8"
    return response.text


def parse_chapters(html: str, limit: int) -> list[str]:
    """從 HTML 內容解析並回傳指定筆數的主章節文字清單。"""
    soup = BeautifulSoup(html, "lxml")
    section = soup.find("section", id="the-python-tutorial")
    if section is None:
        return []

    chapters: list[str] = []
    items = section.find_all("li", class_="toctree-l1")

    for item in items:
        link = item.find("a")
        if link is None:
            continue

        href = link.get("href")
        # 若連結屬性缺少或只含空白，略過這筆資料
        if not isinstance(href, str) or not href.strip():
            continue

        title = link.get_text(strip=True)
        # 用正規表示式拆出開頭的章節編號與章節名稱
        match = re.search(r"^(\d+)\.\s+(.+)$", title)
        if match is None:
            continue

        chapter_number = match.group(1)
        chapter_name = match.group(2)
        # 編號前後留半形空白、「章」後留全形空白，名稱與連結用全形｜隔開
        line = f"第 {chapter_number} 章　{chapter_name}｜{href}"
        chapters.append(line)

        # 收集到指定筆數即可停止，避免多餘處理
        if len(chapters) >= limit:
            break

    return chapters


def open_webpage() -> None:
    """用預設瀏覽器開啟 Python 3.12 官方教學頁面。"""
    webbrowser.open(URL)


def load_chapters() -> None:
    """檢查章節數量、讀取網頁並更新結果區與狀態文字。"""
    raw_value = count_entry.get().strip()

    # 先檢查輸入是否合法，再決定是否清空舊結果，讓錯誤時能保留原資料
    if raw_value == "":
        limit = DEFAULT_COUNT
    else:
        try:
            limit = int(raw_value)
        except ValueError:
            status_label.config(text="請輸入大於 0 的整數。")
            return

        if limit <= 0:
            status_label.config(text="請輸入大於 0 的整數。")
            return

    # 確認輸入有效後才清空舊結果，避免重複累加且在讀取失敗時維持空白
    result_text.delete("1.0", "end")

    try:
        html = fetch_html(URL)
    except requests.exceptions.RequestException:
        status_label.config(text="無法讀取網頁，請確認網路和網址。")
        return

    chapters = parse_chapters(html, limit)
    if not chapters:
        status_label.config(text="找不到章節資料。")
        return

    for chapter in chapters:
        result_text.insert("end", f"{chapter}\n")

    status_label.config(text=f"已讀取 {len(chapters)} 筆章節。")


def reset_form() -> None:
    """將章節數量重設為 5、清空結果區並恢復初始狀態。"""
    count_entry.delete(0, "end")
    count_entry.insert(0, str(DEFAULT_COUNT))
    result_text.delete("1.0", "end")
    status_label.config(text="尚未讀取。")


if __name__ == "__main__":
    form = tk.Tk()
    form.title("Python 教學目錄查詢器")
    form.geometry("540x360")
    form.minsize(400, 220)

    # 主視窗用一欄三列排成上、中、下三區，高度比例維持 1:4:1
    form.columnconfigure(0, weight=1)
    form.rowconfigure(0, weight=1, uniform="rows")
    form.rowconfigure(1, weight=4, uniform="rows")
    form.rowconfigure(2, weight=1, uniform="rows")

    # 上方操作區：標籤與固定寬度輸入框靠左，三顆按鈕平分剩餘寬度
    top_frame = ttk.Frame(form, padding=(8, 6))
    top_frame.grid(row=0, column=0, sticky="nsew")
    top_frame.rowconfigure(0, weight=1)
    top_frame.columnconfigure(2, weight=1, uniform="buttons")
    top_frame.columnconfigure(3, weight=1, uniform="buttons")
    top_frame.columnconfigure(4, weight=1, uniform="buttons")

    count_label = ttk.Label(top_frame, text="章節數量")
    count_label.grid(row=0, column=0, sticky="w", padx=(0, 6))

    count_entry = ttk.Entry(top_frame, width=6)
    count_entry.insert(0, str(DEFAULT_COUNT))
    count_entry.grid(row=0, column=1, sticky="w", padx=(0, 8))

    open_button = tk.Button(
        top_frame,
        text="開啟網頁",
        bg="#E0F2FE",
        fg="#000000",
        relief="flat",
        command=open_webpage,
    )
    open_button.grid(row=0, column=2, sticky="nsew", padx=(0, 4))

    load_button = tk.Button(
        top_frame,
        text="讀取章節",
        bg="#1D4ED8",
        fg="#FFFFFF",
        relief="flat",
        command=load_chapters,
    )
    load_button.grid(row=0, column=3, sticky="nsew", padx=2)

    reset_button = tk.Button(
        top_frame,
        text="重設",
        bg="#FFEDD5",
        fg="#000000",
        relief="flat",
        command=reset_form,
    )
    reset_button.grid(row=0, column=4, sticky="nsew", padx=(4, 0))

    # 中間結果區：設較小初始尺寸以免影響 uniform 比例，並啟用自動折行
    result_text = ScrolledText(form, width=1, height=1, wrap="word")
    result_text.grid(row=1, column=0, sticky="nsew", padx=2)

    # 下方狀態區：靠左顯示目前的狀態訊息
    status_label = ttk.Label(form, text="尚未讀取。", anchor="w")
    status_label.grid(row=2, column=0, sticky="nsew", padx=8, pady=4)

    form.mainloop()
