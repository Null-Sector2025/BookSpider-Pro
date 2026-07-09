"""
BookSpider-Pro Web Novel Downloader
GitHub: https://github.com/Null-Sector2025/BookSpider-Pro
⚠️ 重要法律警告：
1. 本项目仅用于编程技术学习研究，严禁一切商业用途，禁止付费代下、倒卖小说资源、自媒体批量采集盈利；
2. 仅抓取番茄、七猫平台对外公开免费章节，无破解付费内容功能；
3. 全部小说版权归属原作者与对应网文平台，仅允许个人本地离线阅读，禁止二次分发、网盘传播；
4. 使用本工具产生账号封禁、平台投诉、版权纠纷、法律追责全部由使用者自行承担，项目作者不承担任何连带责任。
"""
from flask import Flask, render_template, request, jsonify, send_file
import requests
from bs4 import BeautifulSoup
import os, time, threading, random, re
from ebooklib import epub
from urllib.parse import urljoin

# 全局配置
app = Flask(__name__)
OUTPUT_DIR = "./output"
os.makedirs(OUTPUT_DIR, exist_ok=True)
# 多UA池防识别爬虫
UA_LIST = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Android 14; Mobile) Chrome/126.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15"
]
# 随机请求头
def get_headers(referer_url=""):
    return {
        "User-Agent": random.choice(UA_LIST),
        "Referer": referer_url,
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
    }

# ===================== 番茄小说深度解析模块（完整版真实选择器） =====================
def parse_fanqie_book(book_index_url):
    """
    解析番茄小说书籍目录页，返回书名、作者、简介、完整免费章节列表
    适配 fanqienovel.com 网页端最新页面结构
    """
    try:
        resp = requests.get(book_index_url, headers=get_headers(), timeout=18)
        resp.encoding = "utf-8"
        soup = BeautifulSoup(resp.text, "lxml")

        # 书籍基础信息
        book_name = soup.find("h1").get_text(strip=True) if soup.find("h1") else "未知书名"
        author_tag = soup.select_one("div.author-info a")
        author = author_tag.get_text(strip=True) if author_tag else "未知作者"
        desc_tag = soup.select_one("div.book-desc")
        book_desc = desc_tag.get_text(strip=True) if desc_tag else "无简介"

        # 完整章节列表（分卷章节 item 真实选择器）
        chapter_list = []
        chapter_a_tags = soup.select("div.chapter-item a.chapter-item-title")
        base_domain = "https://fanqienovel.com"
        for a in chapter_a_tags:
            ch_title = a.get_text(strip=True)
            ch_href = a["href"]
            ch_url = urljoin(base_domain, ch_href)
            chapter_list.append({"title": ch_title, "url": ch_url})
        return {
            "platform": "fanqie",
            "name": book_name,
            "author": author,
            "desc": book_desc,
            "chapters": chapter_list
        }
    except Exception as e:
        return {"error": f"番茄目录解析失败：{str(e)}", "chapters": []}

def fetch_fanqie_chapter_content(ch_url):
    """抓取番茄单章正文，清洗广告、乱码、多余标签"""
    try:
        time.sleep(random.uniform(0.7, 1.6)) # 随机延迟防封禁
        resp = requests.get(ch_url, headers=get_headers(referer_url=ch_url), timeout=12)
        resp.encoding = "utf-8"
        soup = BeautifulSoup(resp.text, "lxml")
        # 真实正文容器选择器
        content_box = soup.select_one("div.muye-reader-content.noselect")
        if not content_box:
            return "该章节为付费内容，无法抓取"
        # 清除广告、弹窗、无用标签
        for ad_tag in content_box.find_all(["div", "script", "span"], class_=re.compile("ad|tip|pop")):
            ad_tag.decompose()
        raw_text = content_box.get_text("\n", strip=True)
        # 清洗重复换行、垃圾文本
        clean_text = re.sub(r"\n{3,}", "\n\n", raw_text)
        return clean_text
    except Exception as e:
        return f"章节读取失败：{str(e)}"

# ===================== 七猫免费小说深度解析模块 =====================
def parse_qimao_book(book_index_url):
    """解析七猫小说目录页，完整提取元数据+免费章节"""
    try:
        resp = requests.get(book_index_url, headers=get_headers(), timeout=18)
        resp.encoding = resp.apparent_encoding
        soup = BeautifulSoup(resp.text, "lxml")

        book_name = soup.find("h1").get_text(strip=True) if soup.find("h1") else "未知书名"
        author_tag = soup.select_one("span.author-name")
        author = author_tag.get_text(strip=True) if author_tag else "未知作者"
        desc_tag = soup.select_one("div.book-intro")
        book_desc = desc_tag.get_text(strip=True) if desc_tag else "无简介"

        chapter_list = []
        chapter_items = soup.select("ul.chapter-list li a")
        base_domain = "https://www.qimao.com"
        for a in chapter_items:
            ch_title = a.get_text(strip=True)
            ch_href = a["href"]
            ch_url = urljoin(base_domain, ch_href)
            chapter_list.append({"title": ch_title, "url": ch_url})
        return {
            "platform": "qimao",
            "name": book_name,
            "author": author,
            "desc": book_desc,
            "chapters": chapter_list
        }
    except Exception as e:
        return {"error": f"七猫目录解析失败：{str(e)}", "chapters": []}

def fetch_qimao_chapter_content(ch_url):
    """七猫单章正文清洗"""
    try:
        time.sleep(random.uniform(0.8, 1.8))
        resp = requests.get(ch_url, headers=get_headers(referer_url=ch_url), timeout=12)
        resp.encoding = resp.apparent_encoding
        soup = BeautifulSoup(resp.text, "lxml")
        content_box = soup.select_one("div.reader-content")
        if not content_box:
            return "该章节为付费内容，无法抓取"
        # 移除广告标签
        for ad in content_box.find_all("div", class_=re.compile("ad|read-tip")):
            ad.decompose()
        raw_text = content_box.get_text("\n", strip=True)
        clean_text = re.sub(r"\n{3,}", "\n\n", raw_text)
        return clean_text
    except Exception as e:
        return f"章节读取失败：{str(e)}"

# ===================== 文件生成工具 TXT / EPUB =====================
def generate_txt(book_info, save_path):
    """生成纯文本完整小说"""
    with open(save_path, "w", encoding="utf-8") as f:
        f.write(f"书名：{book_info['name']}\n作者：{book_info['author']}\n简介：{book_info['desc']}\n\n====================\n\n")
        for ch in book_info["chapters"]:
            if book_info["platform"] == "fanqie":
                content = fetch_fanqie_chapter_content(ch["url"])
            else:
                content = fetch_qimao_chapter_content(ch["url"])
            f.write(f"【{ch['title']}】\n{content}\n\n")

def generate_epub(book_info, save_path):
    """生成标准EPUB电子书，支持阅读器目录跳转"""
    book = epub.EpubBook()
    book.set_title(book_info["name"])
    book.set_author(book_info["author"])
    book.set_language("zh")
    book.add_metadata("dc", "description", book_info["desc"])
    chapter_items = []
    for idx, ch in enumerate(book_info["chapters"]):
        if book_info["platform"] == "fanqie":
            text = fetch_fanqie_chapter_content(ch["url"])
        else:
            text = fetch_qimao_chapter_content(ch["url"])
        chap_html = epub.EpubHtml(title=ch["title"], file_name=f"chap_{idx}.xhtml", lang="zh")
        safe_content = text.replace("\n", "<br/>")
        chap_html.content = f"<h2>{ch['title']}</h2><p>{safe_content}</p>"
        book.add_item(chap_html)
        chapter_items.append(chap_html)
    book.toc = tuple(chapter_items)
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    epub.write_epub(save_path, book)

# ===================== Web 路由接口 =====================
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/get_book_info", methods=["POST"])
def api_get_book_info():
    """预解析书籍，返回书名、章节总数预览"""
    data = request.json
    url = data.get("url", "").strip()
    if "fanqienovel.com" in url:
        book = parse_fanqie_book(url)
    elif "qimao.com" in url:
        book = parse_qimao_book(url)
    else:
        return jsonify({"code": 400, "msg": "仅支持番茄小说、七猫免费小说链接"})
    if "error" in book:
        return jsonify({"code": 500, "msg": book["error"]})
    return jsonify({
        "code": 200,
        "name": book["name"],
        "author": book["author"],
        "desc": book["desc"],
        "chapter_count": len(book["chapters"])
    })

@app.route("/api/start_download", methods=["POST"])
def api_start_download():
    """后台异步下载任务"""
    data = request.json
    url = data.get("url", "").strip()
    fmt = data.get("fmt", "txt")
    if "fanqienovel.com" in url:
        book = parse_fanqie_book(url)
    elif "qimao.com" in url:
        book = parse_qimao_book(url)
    else:
        return jsonify({"code": 400, "msg": "链接平台不支持"})
    if "error" in book or len(book["chapters"]) == 0:
        return jsonify({"code": 500, "msg": "未获取到有效免费章节"})
    # 文件名过滤非法字符
    safe_name = re.sub(r'[\/:*?"<>|]', "_", book["name"])
    save_file = os.path.join(OUTPUT_DIR, f"{safe_name}.{fmt}")
    # 后台线程执行下载，不阻塞页面
    def task_thread():
        try:
            if fmt == "txt":
                generate_txt(book, save_file)
            elif fmt == "epub":
                generate_epub(book, save_file)
        except Exception as err:
            print(f"下载任务异常：{err}")
    threading.Thread(target=task_thread, daemon=True).start()
    return jsonify({
        "code": 200,
        "msg": "下载任务已后台运行，完成后可下载文件",
        "filename": f"{safe_name}.{fmt}"
    })

@app.route("/file/<filename>")
def send_download_file(filename):
    file_path = os.path.join(OUTPUT_DIR, filename)
    if os.path.exists(file_path):
        return send_file(file_path, as_attachment=True)
    return "文件尚未生成，请等待爬取完成后刷新页面下载"

if __name__ == "__main__":
    # 0.0.0.0 允许局域网/SSH端口转发访问WebUI
    app.run(host="0.0.0.0", port=8080, debug=False)
