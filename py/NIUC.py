import json
import os
import hashlib
import time
import threading
import base64
import struct
import tempfile
import re
import urllib.request
import urllib.parse
import urllib.error
import weakref

try:
    import requests
except ImportError:
    requests = None

try:
    from concurrent.futures import (ThreadPoolExecutor,
        wait as _cf_wait,
        FIRST_COMPLETED)
except ImportError:
    ThreadPoolExecutor = None
    _cf_wait = None
    FIRST_COMPLETED = None

PAN115_COOKIE = (
    "UID=7090991_R1_1785487771; CID=3c1a3ab03cfc92b0b7c80db6efa950c6; "
                      "SEID=81ec0f1ad4aa99de925b609465a91c20d8894da910834a59f27cb239ebc5eb70412b456e8e91fff5654dc089a9d0c153f5fcec844b4cf7fa1b8aac84; "
                      "KID=bc573815d056010f1b8373db03247c3b"
)

P115_SAFE_CODE = ""

FOLDER_PIC = "https://img.icons8.com/fluency/96/folder-invoices--v1.png"
VIDEO_PIC = "https://img.icons8.com/color/48/video.png"
VIDEO_EXTS = (
    ".mp4", ".mkv", ".webm", ".avi", ".wmv", ".flv", ".mov",
    ".mpeg", ".mpg", ".m4v", ".ts", ".m2ts", ".3gp", ".rm",
    ".rmvb", ".iso",
)

def _to_text(v):
    return str(v or "").strip()

def _safe_int(v, default=0):
    try:
        return int(v)
    except Exception:
        try:
            return int(str(v or "").strip() or default)
        except Exception:
            return default

def _format_size(size):
    try:
        n = float(size or 0)
    except Exception:
        return "0B"
    if n <= 0:
        return "0B"
    units = ("B", "KB", "MB", "GB", "TB")
    idx = 0
    val = n
    while val >= 1024 and idx < 4:
        val /= 1024.0
        idx += 1
    if idx == 0:
        fixed = 0
    elif val >= 100:
        fixed = 0
    elif val >= 10:
        fixed = 1
    else:
        fixed = 2
    return "%.*f%s" % (fixed, val, units[idx])

from html import unescape

API = "https://rulel.com/wp-json/wp/v2"

HOST = "https://rulel.com"

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

CAT_ID = 22392

CATE = [
    {"type_id": str(CAT_ID), "type_name": "全部磁力"},
    {"type_id": "22393", "type_name": "亚洲有码"},
    {"type_id": "22395", "type_name": "亚洲无码"},
    {"type_id": "22396", "type_name": "欧美无码"},
    {"type_id": "22394", "type_name": "国产原创"},
    {"type_id": "20222", "type_name": "中文字幕"},
]

TAG_IDS = {22393, 22395, 22396, 22394, 20222}

PER_PAGE = 12

CAT_IDS = str(CAT_ID)

PIC_PROXY = {
    "mode": "origin",
    "port": 9978,
    "mirrors": ("https://wsrv.nl/", "https://images.weserv.nl/"),
    "fallback": "https://img.icons8.com/color/48/video.png",
}

PAN115_APP_VER = "4.8.2"
PAN115_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36 "
             "115Browser/36.0.0 Chromium/125")
# 取链/播放统一用普通 Chrome UA：115 直链与生成时的 UA+cookie 绑定鉴权，
# 用 115Browser UA 生成的直链在 TVBox 盒子里会因 UA 不匹配而 403 转圈。
# 与盘搜 P115_WEB_UA 保持一致，盒子端实际播放可正常带 cookie。
PAN115_WEB_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                 "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36")

PAN115_FILE_PREFIX = "pan115f:"
OFF_PREFIX_115 = "http://115off/"

PAN115_PAGE_SIZE = 115
PAN115_SEARCH_LIMIT = 50
PAN115_POLL_TIMEOUT = 30
PAN115_POLL_INTERVAL = 1
PAN115_PLAY_WAIT = 30
PAN115_SKIP_KEYWORDS = ("sample", "trailer", "preview", "预告", "预告片",
    "cm.", "cm_", "-cm", "_cm")
PAN115_OFFLINE_DIR_NAMES = ("云下载", "离线下载", "磁力离线")
# 旧硬编码 cid 已失效（列它返回根目录）；置空 → 只信动态发现的离线根
PAN115_OFFLINE_DIR_CID = ""

PAN115_URL_TTL = 1800
PAN115_SUBMIT_COOLDOWN = 8
PAN115_TASK_LIST_TTL = 2.0
PAN115_TASK_LIST_POLL_TTL = 0.6
PAN115_POLL_FAST = 0.4
PAN115_TASK_PAGE_LIMIT = 30
PAN115_FIND_PAGES = 4
PAN115_MAX_TRACKED = 3
PAN115_MONITOR_IDLE = 10.0
PAN115_MONITOR_BUSY = 3.0
PAN115_MONITOR_MAX_AGE = 7200
PAN115_TASK_WAIT_MAX = 45
PAN115_RESOLVE_MAX_AGE = 600
PAN115_FAILED_TTL = 60
PAN115_FILE_URL_TTL = 1500
PAN115_FILE_URL_FAIL_TTL = 10
PAN115_FILE_URL_CACHE_MAX = 200
PAN115_DISK_CACHE_MAX = 400
# 首点策略：OK影视 播放器不跟随本地代理 302（桥接地址只会一直转圈），
# 因此一律在 playerContent 内短轮询把直链拿到后直接返回，绝不返回桥接地址。
PAN115_BRIDGE = False
PAN115_BRIDGE_PORT = 9978
PAN115_BRIDGE_HOP_WAIT = 1.2
PAN115_BRIDGE_MAX_HOPS = 18
PAN115_FAST_BUDGET = 2.0
PAN115_FIRST_WAIT = 60.0
P115_DELAY_DELETE = 0
P115_KEEP_PREV = 0

PAN115_RSA_N = 0x8686980c0f5a24c4b9d43020cd2c22703ff3f450756529058b1cf88f09b8602136477198a6e2683149659bd122c33592fdb5ad47944ad1ea4d36c6b172aad6338c3bb6ac6227502d010993ac967d1aef00f0c8e038de2e4d3bc2ec368af2e9f10a6f1eda4f7262f136420c07c331b871bf139f74f3010e3c4fe57df3afb71683
PAN115_RSA_E = 0x10001
PAN115_KEY_TABLE = bytes([
    240, 229, 105, 174, 191, 220, 191, 138, 26, 69, 232, 190, 125, 166, 115, 184,
    222, 143, 231, 196, 69, 218, 134, 196, 155, 100, 139, 20, 106, 180, 241, 170,
    56, 1, 53, 158, 38, 105, 44, 134, 0, 107, 79, 165, 54, 52, 98, 166,
    42, 150, 104, 24, 242, 74, 253, 189, 107, 151, 143, 77, 143, 137, 19, 183,
    108, 142, 147, 237, 14, 13, 72, 62, 215, 47, 136, 216, 254, 254, 126, 134,
    80, 149, 79, 209, 235, 131, 38, 52, 219, 102, 123, 156, 126, 157, 122, 129,
    50, 234, 182, 51, 222, 58, 169, 89, 52, 102, 59, 170, 186, 129, 96, 72,
    185, 213, 129, 156, 248, 108, 132, 119, 255, 84, 120, 38, 95, 190, 232, 30,
    54, 159, 52, 128, 92, 69, 44, 155, 118, 213, 27, 143, 204, 195, 184, 245,
])

_PAN115_LIXIAN_HEADERS = {
    "User-Agent": PAN115_UA,
    "Content-Type": "application/x-www-form-urlencoded",
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://115.com/web/lixian/",
    "Origin": "https://115.com",
}
_PAN115_FILES_HEADERS = {
    "User-Agent": PAN115_UA,
    "Referer": "https://webapi.115.com/bridge_2.0.html?namespace=Core.DataAccess&api=UDataAPI&_t=v5",
    "X-Requested-With": "XMLHttpRequest",
    "Accept": "application/json, text/plain, */*",
}
_PAN115_SEARCH_HEADERS = {
    "User-Agent": PAN115_UA,
    "Referer": "https://115.com/",
    "Accept": "application/json, text/plain, */*",
}

def _115_env(name, default=""):
    try:
        return os.environ.get(name, default) or default
    except Exception:
        return default

def _115_json(text, fallback=None):
    try:
        return json.loads(str(text or ""))
    except Exception:
        return fallback if fallback is not None else {}

def _115_deep_find(obj, keys):
    if isinstance(obj, dict):
        for k in keys:
            v = obj.get(k)
            if isinstance(v, str) and v.strip():
                return v.strip()
        for v in obj.values():
            r = _115_deep_find(v, keys)
            if r:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = _115_deep_find(v, keys)
            if r:
                return r
    return ""

def _115_chunks(start, end, step=1):
    out = []
    nxt = start + step
    while nxt < end:
        out.append((start, nxt))
        start = nxt
        nxt += step
    if start != end:
        out.append((start, end))
    return out

def _115_bytes_to_int(b):
    out = 0
    for byte in b:
        out = (out << 8) | byte
    return out

def _115_int_to_bytes(value, length=None):
    if length is None:
        length = max(1, (value.bit_length() + 7) // 8)
    out = bytearray(length)
    for i in range(length - 1, -1, -1):
        out[i] = value & 0xFF
        value >>= 8
    return bytes(out)

def _115_xor_bytes(a, b):
    return bytes(x ^ y for x, y in zip(a, b))

def _115_xor_by_key(input_bytes, key):
    out = bytearray(len(input_bytes))
    head = len(input_bytes) & 3
    if head:
        out[0:head] = _115_xor_bytes(input_bytes[0:head], key[0:head])
    for (f, t) in _115_chunks(head, len(input_bytes), len(key)):
        seg = input_bytes[f:t]
        klen = len(key)
        for i in range(len(seg)):
            out[f + i] = seg[i] ^ key[i % klen]
    return bytes(out)

def _115_mod_pow(base, exp, mod):
    if mod == 1:
        return 0
    result = 1
    base %= mod
    while exp:
        if exp & 1:
            result = (result * base) % mod
        exp >>= 1
        base = (base * base) % mod
    return result

def _115_encode_block(input_bytes):
    block = bytearray(128)
    fill_end = 127 - len(input_bytes)
    for i in range(1, max(1, fill_end)):
        block[i] = 2
    block[0] = 0
    block[128 - len(input_bytes):128] = input_bytes
    return _115_bytes_to_int(bytes(block))

def _115_table_key(seed, length):
    out = bytearray(length)
    n = length * (length - 1)
    s = 0
    for i in range(length):
        mixed = (seed[i] + PAN115_KEY_TABLE[s]) & 255
        out[i] = PAN115_KEY_TABLE[n] ^ mixed
        n -= length
        s += length
    return bytes(out)

def _115_encrypt_payload(value):
    input_bytes = value.encode("utf-8") if isinstance(value, str) \
        else bytes(value)
    step1 = _115_xor_by_key(input_bytes, bytes([141, 165, 165, 141]))
    step2 = step1[::-1]
    step3 = _115_xor_by_key(
        step2, bytes([120, 6, 173, 76, 51, 134, 93, 24, 76, 1, 63, 70]))
    padded = bytes(16) + step3
    blocks = _115_chunks(0, len(padded), 117)
    out = bytearray(len(blocks) * 128)
    pos = 0
    for (f, t) in blocks:
        enc = _115_mod_pow(_115_encode_block(padded[f:t]),
                           PAN115_RSA_E, PAN115_RSA_N)
        out[pos:pos + 128] = _115_int_to_bytes(enc, 128)
        pos += 128
    return base64.b64encode(bytes(out)).decode("ascii")

def _115_decrypt_payload(value):
    raw = base64.b64decode(value)
    merged = bytearray()
    for (f, t) in _115_chunks(0, len(raw), 128):
        dec = _115_int_to_bytes(
            _115_mod_pow(_115_bytes_to_int(raw[f:t]),
                         PAN115_RSA_E, PAN115_RSA_N))

        idx = dec.find(b"\x00", 1)
        merged.extend(dec[idx + 1:] if idx >= 0 else dec)
    if len(merged) < 16:
        return ""
    seed = merged[0:16]
    key = _115_table_key(seed, 12)
    body = _115_xor_by_key(merged[16:], key)[::-1]
    plain = _115_xor_by_key(body, bytes([141, 165, 165, 141]))
    try:
        return plain.decode("utf-8")
    except Exception:
        return ""

def _115_build_downurl_body(payload_dict):
    enc = _115_encrypt_payload(
        json.dumps(payload_dict, separators=(",", ":")))
    return "data=" + urllib.parse.quote(enc, safe="")

def _115_extract_encrypted(data):
    if isinstance(data, str):
        try:
            parsed = json.loads(data)
        except Exception:
            return data, None
        return _115_extract_encrypted(parsed)
    if isinstance(data, dict):
        enc = ""
        d = data.get("data")
        if isinstance(d, str):
            enc = d
        elif isinstance(d, dict) and isinstance(d.get("data"), str):
            enc = d["data"]
        return enc, data
    return "", data

def _115_decode_downurl_response(data):
    enc, payload = _115_extract_encrypted(data)
    if not enc:
        return payload or {}
    try:
        return json.loads(_115_decrypt_payload(enc))
    except Exception:
        if isinstance(payload, dict):
            return payload
        raise

def _115_find_url_deep(obj):
    return _115_deep_find(obj, ("url",))

def _115_find_msg_deep(obj):
    return _115_deep_find(obj, ("msg", "message", "error"))

def _115_scan_url(text):
    try:
        text = str(text or "")
    except Exception:
        return ""
    # 只认视频直链：错误页/HTML 里的 png/css/js 等绝不能当播放地址
    # （405 阿里云错误页背景图曾被当成直链返回 → 播放器播图片）
    bad_host = ("errors.aliyun.com", "g.alicdn.com", "alicdn.com",
                ".png", ".jpg", ".jpeg", ".gif", ".svg", ".css", ".js",
                ".woff", ".ico", "error")
    for u in re.findall(r"https?://[^\s\"'<>\\)]+", text):
        low = u.lower()
        if low.endswith(VIDEO_EXTS) or ".m3u8" in low:
            if any(b in low for b in bad_host):
                continue
            return u
    return ""

def _115_set_cookie_text(set_cookie):
    if not set_cookie:
        return ""
    if isinstance(set_cookie, str):
        set_cookie = [set_cookie]
    pairs = []
    for v in set_cookie:
        kv = str(v).split(";")[0].strip()
        if kv:
            pairs.append(kv)
    return "; ".join(pairs)

_115_DISK_LOCK = threading.Lock()

def _115_cache_path():
    try:
        return os.path.join(tempfile.gettempdir(),
                            "niuc_pan115_cache.json")
    except Exception:
        return ""

def _115_disk_load():
    path = _115_cache_path()
    data = {}
    if path:
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}
    if not isinstance(data, dict):
        data = {}
    pc = data.get("pc") if isinstance(data.get("pc"), dict) else {}
    url = data.get("u") if isinstance(data.get("u"), dict) else {}
    f = data.get("f") if isinstance(data.get("f"), dict) else {}
    n = data.get("n") if isinstance(data.get("n"), dict) else {}
    # 离线已成功标记：跨重启保留，详情首开不依赖内存 offline_ok/任务列表
    ok = data.get("ok") if isinstance(data.get("ok"), dict) else {}
    return {"pc": pc, "u": url, "f": f, "n": n, "ok": ok}

def _115_disk_save(data):
    path = _115_cache_path()
    if not path:
        return
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, path)
    except Exception:
        pass

def _115_url_expire(url, ttl=PAN115_URL_TTL):
    now = time.time()
    exp = now + ttl
    try:
        q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        t = int((q.get("t") or ["0"])[0])
        if t > now + 30:
            exp = min(t, exp) if ttl else t
    except Exception:
        pass
    return exp

# ==================== 115 本地播放中转服务 ====================
# 根因：OK影视 playerContent 阻塞时 App 一直转圈（超过 1 分钟也不杀），
# 而 115 离线任务动辄 10~60s 才能取链，首点必然卡死。
# 方案：启一个 127.0.0.1 随机端口的 ThreadingHTTPServer，playerContent
# 立刻返回本地中转地址；播放器自己连上来，中转在后台等 115 就绪后以
# 200/206 + Content-Range 直推 CDN 字节流。App 转圈秒停，改由播放器
# 自身的 loading 态承接等待（msda.py HLS 本地服务同款，已验证可用）。
_P115_RELAY_SRV = {"base": "", "tried": False, "spider": None}
_P115_RELAY_LOCK = threading.Lock()
_P115_RELAY_WAIT = 120.0


def _p115_relay_base(spider):
    """启动/复用 115 本地中转 HTTP 服务，返回 http://127.0.0.1:<port>。"""
    if _P115_RELAY_SRV["base"]:
        _P115_RELAY_SRV["spider"] = spider
        return _P115_RELAY_SRV["base"]
    if _P115_RELAY_SRV["tried"]:
        return ""
    with _P115_RELAY_LOCK:
        if _P115_RELAY_SRV["base"]:
            _P115_RELAY_SRV["spider"] = spider
            return _P115_RELAY_SRV["base"]
        if _P115_RELAY_SRV["tried"]:
            return ""
        _P115_RELAY_SRV["tried"] = True
        try:
            try:
                from http.server import (BaseHTTPRequestHandler,
                                         ThreadingHTTPServer)
            except ImportError:   # Python 3.6 无 ThreadingHTTPServer
                import socketserver
                from http.server import BaseHTTPRequestHandler, HTTPServer

                class ThreadingHTTPServer(socketserver.ThreadingMixIn,
                                          HTTPServer):
                    daemon_threads = True

            class _P115RelayHandler(BaseHTTPRequestHandler):
                server_version = "niuc-115"

                def log_message(self, fmt, *args):
                    pass                # 电视端 stdout 很贵，别刷日志

                def do_GET(self):
                    self._serve(True)

                def do_HEAD(self):
                    self._serve(False)

                def _serve(self, with_body):
                    path = (self.path or "").split("?", 1)[0]
                    if not path.startswith("/niuc115/"):
                        self.send_error(404)
                        return
                    info_hash = path[len("/niuc115/"):].split(
                        "/", 1)[0].lower()
                    spider = getattr(self.server, "p115_spider", None)
                    if spider is None or not info_hash:
                        self.send_error(503, "115 relay not ready")
                        return
                    if info_hash == "__probe__":
                        # 自检专用：立刻 503，避免触发慢探测导致回环探活超时
                        self.send_error(503, "probe ok")
                        return
                    deadline = time.time() + _P115_RELAY_WAIT
                    cdn_url = ""
                    ck = ""
                    pc_hit = ""
                    while time.time() < deadline:
                        try:
                            url, pc = spider._115_bridge_probe(info_hash, "")
                        except Exception:
                            url, pc = "", ""
                        if url:
                            cdn_url = url
                            pc_hit = pc
                            rec = spider._115_disk_get_url(info_hash) or {}
                            ck = _to_text(rec.get("ck") or "")
                            if not ck:
                                mem = spider._cache_115_url.get(info_hash)
                                if isinstance(mem, dict):
                                    ck = _to_text(mem.get("cookie") or "")
                            break
                        time.sleep(0.5)
                    if not cdn_url:
                        self.send_error(503, "115 offline not ready")
                        return
                    if pc_hit:
                        try:
                            spider._115_book_async(info_hash, pc_hit)
                        except Exception:
                            pass
                    client_range = self.headers.get("Range", "")
                    resp = None
                    responded = False
                    try:
                        resp = spider._115_relay_fetch(
                            cdn_url, ck, client_range)
                        status = resp.status_code
                        ctype = resp.headers.get("Content-Type") \
                            or "video/mp4"
                        content_range = resp.headers.get(
                            "Content-Range", "")
                        accept_ranges = resp.headers.get(
                            "Accept-Ranges", "bytes")
                        length = resp.headers.get("Content-Length")
                        self.send_response(status)
                        responded = True
                        self.send_header("Content-Type", ctype)
                        if length is not None:
                            self.send_header("Content-Length", str(length))
                        if content_range:
                            self.send_header("Content-Range",
                                             content_range)
                        if accept_ranges:
                            self.send_header("Accept-Ranges",
                                             accept_ranges)
                        self.send_header("Cache-Control", "no-store")
                        self.send_header(
                            "Access-Control-Allow-Origin", "*")
                        self.end_headers()
                        if with_body:
                            for chunk in resp.iter_content(
                                    chunk_size=65536):
                                if chunk:
                                    self.wfile.write(chunk)
                    except (BrokenPipeError, ConnectionResetError):
                        pass
                    except Exception:
                        if not responded:
                            try:
                                self.send_error(502)
                            except Exception:
                                pass
                    finally:
                        if resp is not None:
                            try:
                                resp.close()
                            except Exception:
                                pass

            httpd = ThreadingHTTPServer(("127.0.0.1", 0), _P115RelayHandler)
            httpd.daemon_threads = True
            httpd.p115_spider = spider
            t = threading.Thread(target=httpd.serve_forever,
                                 kwargs={"poll_interval": 0.2})
            t.daemon = True
            t.start()
            base = "http://127.0.0.1:%d" % httpd.server_address[1]
            # 回环自检：绕开 http_proxy
            alive = False
            try:
                opener = urllib.request.build_opener(
                    urllib.request.ProxyHandler({}))
                opener.open(base + "/niuc115/__probe__", timeout=3)
            except Exception as e:
                alive = getattr(e, "code", None) in (503, 404)
            if alive:
                _P115_RELAY_SRV["base"] = base
                _P115_RELAY_SRV["spider"] = spider
            else:
                try:
                    httpd.shutdown()
                except Exception:
                    pass
                _P115_RELAY_SRV["base"] = ""
        except Exception:
            _P115_RELAY_SRV["base"] = ""
        return _P115_RELAY_SRV["base"]


class Pan115Spider:

    def __init__(self):
        self.s = None
        self.session = None
        self.sess = None
        self.cookie = PAN115_COOKIE
        self.enable_offline_115 = True
        self.enable_offline_monitor = True
        self.enable_offline_prewarm = True
        self.pan115_prewarm_count = 3
        self.pan115_timeout = PAN115_POLL_TIMEOUT
        self.pan115_play_wait = PAN115_PLAY_WAIT
        self.pan115_first_wait = PAN115_FIRST_WAIT
        self.pan115_find_pages = PAN115_FIND_PAGES
        self.pan115_file_url_ttl = PAN115_FILE_URL_TTL
        self.pan115_file_url_fail_ttl = PAN115_FILE_URL_FAIL_TTL
        self.pan115_save_path = "0"
        self._cache_115_url = {}
        self._cache_115_file = {}
        self._cache_115_task = {}
        self._115_file_url_cache = {}
        self._115_file_url_fail = {}
        self._115_last_submit = {}
        # 离线已成功可播的 info_hash；详情简介展示用，不进播放 msg
        self._115_offline_ok = {}
        self._115_task_list_ts = 0.0
        self._115_task_list_tasks = []
        self._115_task_list1_ts = 0.0
        self._115_task_list1_tasks = []
        self._115_disk_data = _115_disk_load()
        # 从磁盘 ok 表回填 offline_ok：跨重启/任务列表清空后详情首开仍显示成功
        try:
            for _hk in (self._115_disk_data.get("ok") or {}):
                _hk2 = _to_text(_hk).lower()
                if _hk2:
                    self._115_offline_ok[_hk2] = True
        except Exception:
            pass
        self._115_active_wait = 0
        self._115_monitor_thread = None
        self._115_monitor_stop = False
        self._115_monitor_lock = threading.Lock()
        self._offline_lock = threading.RLock()
        self._offline_pending = set()
        self._115_delay_delete = P115_DELAY_DELETE
        self._115_keep_prev = P115_KEEP_PREV
        self._115_hist_lock = threading.Lock()
        self._115_last_fid = {}
        self._115_last_name = {}
        self._115_safe_code = P115_SAFE_CODE
        self._115_safe_code_dead = False
        # pickcode -> info_hash / fid，用于 pan115f: 这种"只有 pickcode"的播放
        # 地址也能找回 hash 与待删 fid，否则删除链路会整条断掉。
        self._115_pc_hash = {}
        self._115_pc_fid = {}
        self._115_pc_name = {}
        # 落盘 CDN直链 pickcode -> 文件夹fid/hash 映射（照光鸭 _cache_cdn），
        # 播放器缓存直链回来、跨进程、目录被风控时靠它反查触发删除链。
        self._cache_cdn_115 = {}
        self._115_search_fid = {}
        self._115_purge_off = False
        self._115_purge_miss = 0
        self.pan115_bridge = PAN115_BRIDGE
        self.pan115_bridge_port = PAN115_BRIDGE_PORT
        self.pan115_bridge_hops = PAN115_BRIDGE_MAX_HOPS

    def getName(self):
        return "115盘"

    def getDependence(self):
        return []

    def init(self, extend=""):
        if isinstance(extend, str) and extend.strip().startswith("{"):
            try:
                extend = json.loads(extend)
            except Exception:
                extend = {}
        if not isinstance(extend, dict):
            extend = {}
        p115 = extend.get("pan115") \
            if isinstance(extend.get("pan115"), dict) else {}
        self.cookie = (
            _to_text(extend.get("pan115Cookie") or extend.get("pan115_cookie")
                     or p115.get("cookie"))
            or _115_env("PAN115_COOKIE") or _115_env("Y115_COOKIE")
            or _115_env("MY115_COOKIE") or PAN115_COOKIE
        )
        if "enableOffline115" in extend:
            self.enable_offline_115 = bool(extend["enableOffline115"])
        if "pan115Monitor" in extend:
            self.enable_offline_monitor = bool(extend["pan115Monitor"])
        if "pan115Prewarm" in extend:
            self.enable_offline_prewarm = bool(extend["pan115Prewarm"])
        if extend.get("pan115PrewarmCount") is not None:
            try:
                self.pan115_prewarm_count = max(
                    0, int(extend["pan115PrewarmCount"]))
            except Exception:
                pass
        if extend.get("pan115Timeout"):
            try:
                self.pan115_timeout = max(5, int(extend["pan115Timeout"]))
            except Exception:
                pass
        for _key in ("pan115PlayWait", "pan115FirstWait"):
            if extend.get(_key) is not None:
                try:
                    _w = max(0, min(180, int(extend[_key])))
                    self.pan115_play_wait = _w
                    self.pan115_first_wait = _w
                except Exception:
                    pass
                break
        if extend.get("pan115FindPages") is not None:
            try:
                self.pan115_find_pages = max(
                    1, min(10, int(extend["pan115FindPages"])))
            except Exception:
                pass
        if extend.get("pan115SavePath") is not None:
            self.pan115_save_path = _to_text(
                extend.get("pan115SavePath")) or "0"
        if extend.get("p115DelayDelete") is not None:
            try:
                self._115_delay_delete = max(
                    0, min(86400, int(extend["p115DelayDelete"])))
            except Exception:
                pass
        if extend.get("p115KeepPrev") is not None:
            try:
                self._115_keep_prev = max(
                    0, min(5, int(extend["p115KeepPrev"])))
            except Exception:
                pass
        _sc = None
        if "p115SafeCode" in extend:
            _sc = _to_text(extend.get("p115SafeCode"))
        elif "PAN_115_SAFE_CODE" in os.environ:
            _sc = _to_text(os.environ.get("PAN_115_SAFE_CODE"))
        if _sc is not None:
            self._115_safe_code = (
                "" if _sc.strip().lower() in (
                    "", "0", "off", "false", "none", "no", "-", "关")
                else _sc)
        for _key, _attr, _lo, _hi in (
            ("pan115FileUrlTTL", "pan115_file_url_ttl", 10, 86400),
            ("pan115UrlFailTTL", "pan115_file_url_fail_ttl", 0, 600),
        ):
            _val = extend.get(_key, p115.get(_key))
            if _val is None:
                continue
            try:
                setattr(self, _attr, max(_lo, min(_hi, int(_val))))
            except Exception:
                pass
        if "pan115Bridge" in extend or "pan115Bridge" in p115:
            _bv = extend.get("pan115Bridge", p115.get("pan115Bridge"))
            self.pan115_bridge = bool(_bv) and str(_bv).lower() not in (
                "0", "off", "false", "no", "none", "关")
        _bport = extend.get("pan115BridgePort", p115.get("pan115BridgePort"))
        if _bport is not None:
            _bport = _safe_int(_bport, PAN115_BRIDGE_PORT)
            if _bport > 0:
                self.pan115_bridge_port = _bport
        _bwait = extend.get("pan115BridgeWait", p115.get("pan115BridgeWait"))
        if _bwait is not None:
            try:
                _bwait = max(10, min(1800, int(_bwait)))
                self.pan115_bridge_hops = max(
                    2, int(_bwait / PAN115_BRIDGE_HOP_WAIT))
            except Exception:
                pass
        if requests and self.session is None:
            self.session = requests.Session()
            self.session.headers.update({
                "User-Agent": PAN115_UA,
                "Accept": "application/json, text/plain, */*",
            })
            self.s = self.session
            self.sess = self.session

    def homeContent(self, filter=None):
        return {"class": [], "filters": {}}

    def homeVideoContent(self):
        return {"list": []}

    def categoryContent(self, tid, pg=1, filter=None, extend=None):
        return {"list": [], "page": 1, "pagecount": 1,
                "limit": PAN115_PAGE_SIZE, "total": 0}

    def searchContent(self, key, quick=False, pg="1"):
        return {"list": [], "page": 1, "pagecount": 1,
                "limit": PAN115_SEARCH_LIMIT, "total": 0}

    def detailContent(self, ids):
        vid = str(ids[0]) if isinstance(ids, (list, tuple)) and ids \
            else str(ids or "")
        if vid.startswith(PAN115_FILE_PREFIX):
            return {"list": [{
                "vod_id": vid, "vod_name": "115文件", "vod_pic": VIDEO_PIC,
                "vod_content": "115网盘文件",
                "vod_play_from": "115网盘",
                "vod_play_url": "115文件$%s" % vid,
            }]}
        return {"list": []}

    def playerContent(self, flag, ids, vipFlags=None):
        vid = str(ids[0]) if isinstance(ids, (list, tuple)) and ids \
            else str(ids or "")
        if vid.startswith(OFF_PREFIX_115):
            b64 = vid[len(OFF_PREFIX_115):].strip()
            try:
                raw = base64.b64decode(b64.encode("ascii")).decode("utf-8")
            except Exception:
                return {"parse": 0, "jx": 0, "url": "", "header": {},
                        "msg": "磁力解码失败"}
            magnet, title, label, number = raw, "", "", ""
            raw = raw.strip()
            if raw.startswith("{"):
                try:
                    data = json.loads(raw)
                except Exception:
                    data = {}
                if isinstance(data, dict):
                    magnet = _to_text(data.get("m") or "")
                    title = _to_text(data.get("t") or "")
                    label = _to_text(data.get("l") or "")
                    number = _to_text(data.get("n") or "")
            if not magnet:
                return {"parse": 0, "jx": 0, "url": "", "header": {},
                        "msg": "磁力解码失败"}
            return self._115_play_entry(magnet, title, label, number)
        if vid.startswith("115off:"):
            return self._115_play_entry(vid[7:].strip())
        if vid.startswith(PAN115_FILE_PREFIX):
            # 地址形如 pan115f:<pickcode>@<info_hash>，hash 由 _p115_eps 内嵌，
            # 播放时不再依赖反查（反查对"刚离线完还没播过"的集数必然失败）。
            rest = vid[len(PAN115_FILE_PREFIX):].strip()
            info_hash = ""
            if "@" in rest:
                pickcode, info_hash = rest.split("@", 1)
                pickcode = pickcode.strip()
                info_hash = info_hash.strip().lower()
            else:
                pickcode = rest
            if not info_hash:
                info_hash = self._115_hash_of_pc(pickcode)
            if info_hash and pickcode:
                try:
                    self._115_pc_hash[pickcode] = info_hash
                except Exception:
                    pass
            res = self._115_play_pickcode(pickcode, info_hash, remember=False)
            if res.get("url"):
                self._115_book_async(info_hash, pickcode)
                return res
            # 直链瞬未就绪：立刻返回本地中转地址，由播放器连中转等就绪推流。
            # 绝不在 playerContent 里干等（App 会一直转圈）。
            if info_hash:
                relay = self._115_relay_url(info_hash)
                if relay:
                    return {"parse": 0, "jx": 0, "playUrl": "",
                            "url": relay,
                            "header": {"User-Agent": PAN115_WEB_UA}}
                return self._115_play_wait(info_hash, "", "", "", "")
            deadline = time.time() + PAN115_FIRST_WAIT
            while time.time() < deadline:
                time.sleep(0.8)
                res = self._115_play_pickcode(pickcode, info_hash,
                                              remember=False)
                if res.get("url"):
                    self._115_book_async(info_hash, pickcode)
                    return res
            return res
        return {"parse": 0, "jx": 0, "url": "", "header": {},
                "msg": "不支持的播放参数"}

    def localProxy(self, param):
        return [404, "text/plain", b"Not Found", {}]

    def manualVideoCheck(self):
        return False

    def isVideoFormat(self, url):
        return _to_text(url).lower().endswith(VIDEO_EXTS)

    def action(self, action):
        return {}

    def destroy(self):
        self._115_monitor_stop = True
        self._cache_115_url.clear()
        self._cache_115_file.clear()
        self._cache_115_task.clear()
        self._115_file_url_cache.clear()
        self._115_file_url_fail.clear()
        self._115_last_submit.clear()
        self._115_task_list_tasks = []
        try:
            if self.session is not None:
                self.session.close()
        except Exception:
            pass
        self.s = self.session = self.sess = None

    def _115_headers(self, base):
        h = dict(base)
        if self.cookie:
            h["Cookie"] = self.cookie
        return h

    def _115_require(self):
        if not self.cookie:
            raise RuntimeError("未检测到115 Cookie")
        if not requests:
            raise RuntimeError("requests 模块不可用")
        if self.session is None:
            self.session = requests.Session()
            self.session.headers.update({
                "User-Agent": PAN115_UA,
                "Accept": "application/json, text/plain, */*",
            })
            self.s = self.session
            self.sess = self.session

    def _115_disk_get_pc(self, h):
        try:
            return _to_text(self._115_disk_data["pc"].get(h or ""))
        except Exception:
            return ""

    def _115_disk_drop_pc(self, h):
        try:
            if self._115_disk_data["pc"].pop(h, None) is not None:
                self._115_disk_flush()
        except Exception:
            pass

    def _115_disk_get_url(self, h):
        try:
            it = self._115_disk_data["u"].get(h or "")
        except Exception:
            return None
        if not isinstance(it, dict):
            return None
        if not it.get("url") or float(it.get("exp") or 0) <= time.time():
            return None
        return it

    def _115_disk_get_fid(self, h):
        try:
            return _to_text(self._115_disk_data["f"].get((h or "").lower()))
        except Exception:
            return ""

    def _115_disk_put(self, h, pc="", url="", ck="", fid="", name="",
                      ok=False):
        h = (h or "").lower()
        if not h:
            return
        try:
            if pc:
                self._115_disk_data["pc"][h] = pc
            if url:
                self._115_disk_data["u"][h] = {
                    "url": url, "ck": ck or "",
                    "exp": _115_url_expire(url)}
            if fid:
                self._115_disk_data["f"][h] = fid
            if name:
                self._115_disk_data.setdefault("n", {})[h] = name
            if ok:
                # 离线成功标记落盘：跨重启/任务列表清空后详情首开仍能识别
                self._115_disk_data.setdefault("ok", {})[h] = 1
            self._115_disk_flush()
        except Exception:
            pass

    def _115_disk_flush(self):
        with _115_DISK_LOCK:
            now = time.time()
            u = self._115_disk_data.get("u") or {}
            for k in [k for k, v in u.items()
                      if not isinstance(v, dict)
                      or float(v.get("exp") or 0) <= now]:
                u.pop(k, None)
            pc = self._115_disk_data.get("pc") or {}
            if len(pc) > PAN115_DISK_CACHE_MAX:
                for k in list(pc.keys())[:len(pc) - PAN115_DISK_CACHE_MAX]:
                    pc.pop(k, None)
            if len(u) > PAN115_DISK_CACHE_MAX:
                for k in list(u.keys())[:len(u) - PAN115_DISK_CACHE_MAX]:
                    u.pop(k, None)
            _115_disk_save(self._115_disk_data)

    @staticmethod
    def _115_magnet_hash(magnet):
        m = re.search(r"btih:([0-9a-fA-F]{40}|[0-9a-zA-Z]{32})",
                      magnet or "")
        return m.group(1).lower() if m else ""

    @staticmethod
    def _115_result(url, cookie="", msg=""):
        r = {
            "parse": 0, "jx": 0, "playUrl": "", "url": url,
            "header": {"User-Agent": PAN115_WEB_UA, "Cookie": cookie,
                       "Referer": "https://115.com/"},
        }
        if msg:
            r["msg"] = msg
        return r

    def _115_offline_add(self, magnet):
        self._115_require()
        url = "https://115.com/web/lixian/?ct=lixian&ac=add_task_urls"
        # 新离线落到「云下载」根（动态发现），使命名单独可见；
        # 默认 "0" 会落到根目录/任务夹，tidy 找不到根。
        sp = _to_text(self.pan115_save_path or "")
        if not sp or sp == "0":
            try:
                sp = self._115_cloud_root()
            except Exception:
                sp = "0"
        post_data = {"url[0]": magnet, "wp_save_path": sp,
                     "appVer": PAN115_APP_VER}
        r = self.session.post(url,
                              headers=self._115_headers(
                                  _PAN115_LIXIAN_HEADERS),
                              data=post_data, timeout=30)
        try:
            result = r.json()
        except Exception:
            return True, ""
        if isinstance(result, dict) and result.get("state"):
            return True, ""
        if isinstance(result, dict):
            msg = _to_text(result.get("error_msg") or result.get("message")
                           or result.get("errmsg"))
            return False, msg or "添加离线任务失败"
        return False, "添加离线任务失败"

    def _115_task_list(self, page=1):
        url = ("https://115.com/web/lixian/?ct=lixian&ac=task_lists&page=%d"
               % max(1, int(page or 1)))
        r = self.session.get(url,
                             headers=self._115_headers(
                                 _PAN115_LIXIAN_HEADERS),
                             timeout=15)
        data = _115_json(r.text, {})
        tasks = data.get("tasks") if isinstance(data, dict) else None
        return tasks if isinstance(tasks, list) else []

    def _115_collect_tasks(self, first_only=False, max_age=None):
        if max_age is None:
            max_age = PAN115_TASK_LIST_TTL
        pages = max(1, int(self.pan115_find_pages or PAN115_FIND_PAGES))
        now = time.time()
        if (self._115_task_list1_ts > 0
                and now - self._115_task_list1_ts < max_age):
            rows = self._115_task_list1_tasks
        else:
            rows = self._safe_task_page(1)
            self._115_task_list1_tasks = rows
            self._115_task_list1_ts = time.time()
        if not rows:
            return []
        tasks = list(rows)
        if first_only or pages <= 1 or len(rows) < PAN115_TASK_PAGE_LIMIT:
            return tasks
        rest = list(range(2, pages + 1))
        got = {}
        if ThreadPoolExecutor is not None and len(rest) > 1:
            try:
                with ThreadPoolExecutor(max_workers=min(len(rest), 4)) as ex:
                    for p, rs in ex.map(
                            lambda p: (p, self._safe_task_page(p)), rest):
                        got[p] = rs
            except Exception:
                got = {}
        else:
            for p in rest:
                got[p] = self._safe_task_page(p)
        for p in rest:
            rs = got.get(p) or []
            if not rs:
                break
            tasks.extend(rs)
            if len(rs) < PAN115_TASK_PAGE_LIMIT:
                break
        return tasks

    def _safe_task_page(self, p):
        try:
            return self._115_task_list(p)
        except Exception:
            return []

    def _115_cached_task_list(self, ttl=None, first_only=False):
        if ttl is None:
            ttl = PAN115_TASK_LIST_TTL
        if first_only:
            return self._115_collect_tasks(first_only=True, max_age=ttl)
        now = time.time()
        if self._115_task_list_ts > 0 and \
                now - self._115_task_list_ts < ttl:
            return self._115_task_list_tasks
        tasks = self._115_collect_tasks(max_age=ttl)
        self._115_task_list_tasks = tasks
        self._115_task_list_ts = now
        self._115_persist_task_pcs(tasks)
        return tasks

    def _115_persist_task_pcs(self, tasks):
        """把已完成任务的 hash→pickcode 落盘，下次冷启动首点可直接取链，
        不必再全量扫任务列表（盒子端网络慢时这是首点转圈的主因之一）。"""
        try:
            pcs = self._115_disk_data.get("pc")
            if not isinstance(pcs, dict):
                return
            if len(pcs) >= PAN115_DISK_CACHE_MAX:
                return
            changed = False
            for t in tasks or []:
                try:
                    done, failed, pct, msg, pc = self._115_task_detail(t)
                    if not (done and pc):
                        continue
                    hh = _to_text(t.get("info_hash")).lower()
                    if not hh or pcs.get(hh) == pc:
                        continue
                    pcs[hh] = pc
                    changed = True
                except Exception:
                    continue
                if len(pcs) >= PAN115_DISK_CACHE_MAX:
                    break
            if changed:
                self._115_disk_flush()
        except Exception:
            pass

    def _115_invalidate_task_list(self):
        self._115_task_list_ts = 0.0
        self._115_task_list_tasks = []
        self._115_task_list1_ts = 0.0
        self._115_task_list1_tasks = []

    @staticmethod
    def _115_scan_tasks(tasks, info_hash):
        for t in tasks or []:
            try:
                h = _to_text(t.get("info_hash")).lower()
                if h and h == info_hash:
                    return t
            except Exception:
                continue
        return None

    def _115_find_task(self, info_hash, ttl=None, first_only=False):
        info_hash = (info_hash or "").lower()
        if not info_hash:
            return None

        try:
            first = self._115_cached_task_list(ttl=ttl, first_only=True)
        except Exception:
            first = []
        task = self._115_scan_tasks(first, info_hash)
        if task or first_only:
            return task
        try:
            all_tasks = self._115_cached_task_list(ttl=ttl)
        except Exception:
            return None
        return self._115_scan_tasks(all_tasks, info_hash)

    def _115_find_task_safe(self, info_hash, ttl=None, first_only=False):
        try:
            return self._115_find_task(info_hash, ttl=ttl,
                                       first_only=first_only)
        except Exception:
            return None

    @staticmethod
    def _115_task_detail(task):
        if not task:
            return False, False, 0, "任务未找到", ""
        status = _safe_int(task.get("status"), -1)
        pct = _safe_int(task.get("percentDone"), 0)
        name = _to_text(task.get("name"))
        pick_code = _to_text(task.get("pick_code"))
        file_id = _to_text(task.get("file_id"))
        msg = _to_text(task.get("status_text")) \
            or _to_text(task.get("display_status"))
        # 仅真正完成才算 done：status=1 且 98% 时 115 常已带
        # pick_code/file_id，若据此判 done，首点取链一失败就直接
        # return、不再等下载收尾（SONE-689 类首点不播根因）。
        # 下载中仍把 pick_code 透出，便于先试取链、失败再进等待。
        if status == 2 or pct >= 100:
            return True, False, 100, name or "完成", pick_code
        if status < 0:
            return False, True, 0, msg or "115离线失败", ""
        return False, False, pct, name or "下载中", pick_code

    def _115_list_dir(self, cid="0"):
        """列 115 网盘目录（不用 /files/search，绕开风控 911）。"""
        try:
            self._115_require()
            r = self.session.get(
                "https://webapi.115.com/files",
                params={
                    "aid": 1, "cid": _to_text(cid) or "0",
                    "o": "user_ptime", "asc": 0, "offset": 0,
                    "show_dir": 1, "limit": 200, "type": 0,
                    "format": "json",
                },
                headers=self._115_headers(dict(_PAN115_FILES_HEADERS)),
                timeout=20)
            d = _115_json(r.text, {})
            arr = d.get("data") if isinstance(d.get("data"), list) else []
            return arr
        except Exception:
            return []

    def _115_offline_cids(self):
        """115 BT/磁力离线的落点目录（云下载等），动态从根目录定位。
        同时缓存「云下载」根 cid → _115_cloud_root()，供 save_path/tidy 用。"""
        out = []
        cloud = ""
        try:
            for it in self._115_list_dir("0"):
                nm = _to_text(it.get("n") or it.get("name"))
                fc = _safe_int(it.get("fc"), -1)
                if fc == 0 and any(k in nm for k in PAN115_OFFLINE_DIR_NAMES):
                    cid = _to_text(it.get("fid") or it.get("cid"))
                    if cid and cid not in out:
                        out.append(cid)
                    if not cloud and nm == "云下载":
                        cloud = cid
        except Exception:
            pass
        if PAN115_OFFLINE_DIR_CID and PAN115_OFFLINE_DIR_CID not in out:
            out.append(PAN115_OFFLINE_DIR_CID)
        if cloud:
            try:
                self._115_cloud_cid = cloud
            except Exception:
                pass
        return out

    def _115_cloud_root(self):
        """云下载根 cid：优先动态发现；失败退回第一个离线根/根目录。"""
        cid = _to_text(getattr(self, "_115_cloud_cid", "") or "")
        if cid:
            return cid
        try:
            for c in self._115_offline_cids():
                cid = _to_text(getattr(self, "_115_cloud_cid", "") or "")
                if cid:
                    return cid
                if c:
                    return c
        except Exception:
            pass
        return "0"

    @staticmethod
    def _115_magnet_name(magnet):
        """从磁力链接取显示名 dn=，用于按名字在网盘里定位文件夹。"""
        text = _to_text(magnet) or ""
        try:
            q = urllib.parse.parse_qs(
                urllib.parse.urlparse(text).query or "")
            dn = (q.get("dn") or q.get("DN") or [""])[0]
            if dn:
                return urllib.parse.unquote(dn).strip()
        except Exception:
            pass
        m = re.search(r"[?&]dn=([^&]+)", text)
        if m:
            try:
                return urllib.parse.unquote(m.group(1)).strip()
            except Exception:
                return m.group(1).strip()
        return ""

    @staticmethod
    def _115_name_key(name):
        """归一化名字：去扩展名/tmdb 标记/标点空格，转小写。"""
        s = _to_text(name).lower()
        s = re.sub(r"\.[a-z0-9]{1,5}$", "", s)
        s = re.sub(r"[\{\(\[]\s*tmdb(id)?[-_=]?\s*\d+\s*[\}\)\]]", "", s)
        s = re.sub(r"[\s\-_.·　]+", "", s)
        return s

    @staticmethod
    def _115_name_numbers(name):
        return set(re.findall(r"\d{5,}", _to_text(name)))

    def _115_find_video_on_disk(self, name, cid="0"):
        """光鸭式：按名字在网盘里找已落盘的视频，不看离线任务状态。
        115 的 BT 离线会建同名文件夹并把视频放进去，这里先定位文件夹再进里面找视频。
        返回候选 [(pickcode, del_fid, del_name), ...]，del_fid 传文件夹 fid 便于整部删除。
        """
        key = self._115_name_key(name)
        knums = self._115_name_numbers(name)
        if not key:
            return []
        items = self._115_list_dir(cid)
        targets = []
        for it in items:
            if not isinstance(it, dict):
                continue
            fn = _to_text(it.get("n") or it.get("name"))
            fid = _to_text(it.get("fid") or it.get("cid"))
            if not fn or not fid:
                continue
            fkey = self._115_name_key(fn)
            fnums = self._115_name_numbers(fn)
            hit = bool(knums & fnums)
            if not hit and key and (key in fkey or fkey in key):
                # 番号类短 key（含数字，如 sone689）允许子串命中；
                # 过短纯字母 key 仍要求双方较长，避免误配。
                if len(key) >= 10 or (
                        any(c.isdigit() for c in key) and len(key) >= 4):
                    hit = True
            if hit:
                targets.append((it, fn, fid,
                                _safe_int(it.get("fc"), -1) == 0))
        cands = []
        _min_video_size = 100 * 1024 * 1024
        def _skip(name):
            low = _to_text(name).lower()
            return any(k in low for k in PAN115_SKIP_KEYWORDS)
        for it, fn, fid, is_dir in targets:
            pc = _to_text(it.get("pc"))
            if not is_dir and pc and self.isVideoFormat(fn) \
                    and not _skip(fn):
                cands.append((pc, fid, fn, _safe_int(it.get("s"), 0)))
        for it, fn, fid, is_dir in targets:
            if not is_dir:
                continue
            subs = []
            for sub in self._115_list_dir(fid):
                if not isinstance(sub, dict):
                    continue
                sn = _to_text(sub.get("n") or sub.get("name"))
                spc = _to_text(sub.get("pc"))
                if not spc or _skip(sn):
                    continue
                ssize = _safe_int(sub.get("s"), 0)
                if not (self.isVideoFormat(sn) or
                        _safe_int(sub.get("fc"), 0) == 1):
                    continue
                if ssize and ssize < _min_video_size:
                    continue
                subs.append((spc, ssize, sn))
            subs.sort(key=lambda x: x[1], reverse=True)
            for spc, _size, sn in subs:
                cands.append((spc, fid, fn, _size))
        cands.sort(key=lambda x: x[3], reverse=True)
        return [(c[0], c[1], c[2]) for c in cands]

    def _115_quick_probe(self, info_hash):
        task = self._115_find_task_safe(info_hash)
        if not task:
            return None, False, False, 0, "任务不存在", ""
        done, failed, pct, msg, pc = self._115_task_detail(task)
        return task, done, failed, pct, msg, pc

    def _115_downurl(self, pickcode):
        self._115_require()
        body = _115_build_downurl_body({"pickcode": pickcode})
        url = ("https://proapi.115.com/app/chrome/downurl?t=%d"
               % int(time.time()))
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Content-Length": str(len(body)),
            "Cookie": self.cookie,
            "User-Agent": PAN115_WEB_UA,
            "Referer": "https://115.com/",
            "Origin": "https://115.com",
        }
        r = self.session.post(url, data=body, headers=headers, timeout=20)
        # 405/HTML 错误页（阿里云风控）不能当成功：先看状态与类型
        ctype = _to_text(r.headers.get("Content-Type") or "").lower()
        status = getattr(r, "status_code", 0) or 0
        if status != 200 or "json" not in ctype:
            if status == 405 or "html" in ctype:
                return "", self.cookie, (
                    "115接口被拦截(HTTP %s)，请稍后重试" % status)
            # 非 JSON 也别把正文里的杂链接当直链
            if "json" not in ctype and not _to_text(r.text or "").lstrip()[:1] in ("{", "["):
                return "", self.cookie, (
                    "115取链响应异常(HTTP %s, %s)" % (status, ctype[:40]))
        decoded = None
        try:
            decoded = _115_decode_downurl_response(r.text)
        except Exception:
            decoded = None
        real_url = _115_find_url_deep(decoded) if decoded else ""
        if not real_url:

            real_url = _115_scan_url(r.text)
        if not real_url:
            msg = _115_find_msg_deep(decoded) if decoded else ""
            return "", self.cookie, "115限制: %s" % (msg or "未发现下载链接")
        # 不合并 downurl 响应里新下发的 Set-Cookie：直链与"普通 UA + 原始
        # cookie"绑定鉴权，返回原始 cookie 才能与生成的直链自洽，并与盘搜一致。
        return real_url, self.cookie, ""

    def _115_resolve_url(self, pickcode):
        if not pickcode:
            return "", "", "pickcode为空"
        now = time.time()
        hit = self._115_file_url_cache.get(pickcode)
        if hit and now < hit.get("expire", 0) and hit.get("url"):
            return hit["url"], hit.get("cookie") or "", ""
        fail = self._115_file_url_fail.get(pickcode)
        if fail and now - fail.get("ts", 0) < self.pan115_file_url_fail_ttl:
            return "", "", (fail.get("err") or "取链失败")
        url, ck, err = self._115_downurl(pickcode)
        if not url:
            if len(self._115_file_url_fail) >= PAN115_FILE_URL_CACHE_MAX:
                self._115_file_url_fail.clear()
            self._115_file_url_fail[pickcode] = {"ts": now,
                                                 "err": err or "取链失败"}
            return "", "", err or "取链失败"
        self._115_file_url_fail.pop(pickcode, None)
        if len(self._115_file_url_cache) >= PAN115_FILE_URL_CACHE_MAX:
            for k in [k for k, v in self._115_file_url_cache.items()
                      if now >= v.get("expire", 0)]:
                self._115_file_url_cache.pop(k, None)
            if len(self._115_file_url_cache) >= PAN115_FILE_URL_CACHE_MAX:
                self._115_file_url_cache.clear()
        self._115_file_url_cache[pickcode] = {
            "url": url, "cookie": ck,
            "expire": now + self.pan115_file_url_ttl}
        return url, ck, ""

    def _115_forget_url(self, pickcode, info_hash=""):
        pc = _to_text(pickcode)
        if pc:
            try:
                self._115_file_url_cache.pop(pc, None)
            except Exception:
                pass
        h = _to_text(info_hash or "").lower()
        if h:
            try:
                self._cache_115_url.pop(h, None)
                if self._115_disk_data["u"].pop(h, None) is not None:
                    self._115_disk_flush()
            except Exception:
                pass
        if pc:
            try:
                self._115_file_url_fail.pop(pc, None)
            except Exception:
                pass

    def _115_play_pickcode(self, pickcode, info_hash="", remember=True):
        if not pickcode:
            return {"parse": 0, "jx": 0, "url": "", "header": {},
                    "msg": "115 播放参数错误"}
        if info_hash:
            self._115_forget_url(pickcode, info_hash)
        url, ck, err = self._115_resolve_url(pickcode)
        if not url:
            self._115_forget_url(pickcode, info_hash)
            url, ck, err = self._115_resolve_url(pickcode)
        if not url:
            return {"parse": 0, "jx": 0, "url": "", "header": {},
                    "msg": "115取链失败: %s" % err}
        if info_hash:
            self._115_pc_hash[pickcode] = info_hash
            self._cache_115_url[info_hash] = {
                "pickcode": pickcode, "url": url, "cookie": ck,
                "expire": time.time() + PAN115_URL_TTL,
            }
            self._115_disk_put(info_hash, pc=pickcode, url=url, ck=ck)
        # 照光鸭 _note_cdn_link：生成直链时落盘记录 pickcode -> 本部文件夹 fid/hash，
        # 供播放器缓存直链回来、跨进程、目录被风控时反查触发删除链。
        # 注意：_115_fid_of_pc 要列网盘目录（好几次网络往返），播放本身用不到，
        # 只服务删除链记账。首点热路径（remember=False）一律丢后台，先把直链
        # 返回给播放器，记账随后补，省掉首点 0.5~3s 的纯等待。
        def _book_cdn():
            try:
                _folder = _to_text(self._115_pc_fid.get(pickcode))
                if not _folder:
                    _folder, _ = self._115_fid_of_pc(pickcode)
                self._note_115_cdn_link(url, pickcode, _folder, info_hash)
            except Exception:
                pass
        if remember:
            _book_cdn()
        else:
            try:
                threading.Thread(target=_book_cdn, daemon=True).start()
            except Exception:
                pass
        if remember:
            self._note_115_played(info_hash, pickcode)
        if info_hash:
            self._115_offline_ok[info_hash] = True
        return self._115_result(url, ck)

    def _115_redo_offline(self, info_hash, magnet, title="",
                          label="", number=""):
        self._115_forget(info_hash)
        self._cache_115_task.pop(info_hash, None)
        try:
            self._delete_115_task(info_hash)
            self._115_invalidate_task_list()
        except Exception:
            pass
        ok, err = False, ""
        try:
            ok, err = self._115_offline_add(magnet)
            self._115_last_submit[info_hash] = time.time()
        except Exception:
            pass
        if ok and self.pan115_play_wait > 0:
            try:
                task2, wm = self._115_wait_done_task(
                    info_hash, timeout=self.pan115_play_wait)
                if task2:
                    pc2, e2 = self._115_resolve_task_file(task2)
                    if pc2:
                        r2 = self._115_play_or_reoffline(
                            pc2, info_hash, magnet, title, label, number)
                        if r2.get("url"):
                            return r2
                # 等待超时/取链失败：超时前文件可能已入库，再搜一次
                alt = self._115_recover_playable(
                    info_hash, magnet, title, label, number)
                if alt:
                    return alt
            except Exception:
                pass
        return {"parse": 0, "jx": 0, "url": "", "header": {},
                "msg": "请再次点击进入播放"}

    def _115_recover_playable(self, info_hash, magnet, title="",
                              label="", number="", exclude_pc=""):
        """redo 前兜底：按关键词搜盘/列目录找可播文件，避免误删任务重提。"""
        hints = []
        for kw in (number, title, label,
                   self._115_last_name.get(info_hash),
                   self._115_magnet_name(magnet)):
            kw = _to_text(kw)
            if kw and kw not in hints:
                hints.append(kw)
        for kw in hints:
            try:
                pc_s, _err = self._115_pick_from_search(kw)
                if pc_s and pc_s != exclude_pc:
                    self._115_tidy_pc(pc_s, title, label, number)
                    res = self._115_play_pickcode(pc_s, info_hash)
                    if res.get("url"):
                        sf = _to_text(self._115_search_fid.get(pc_s) or "")
                        if sf:
                            self._115_last_fid[info_hash] = sf
                            self._115_disk_put(info_hash, fid=sf, name=kw)
                        self._115_last_name[info_hash] = kw
                        self._cache_115_file[info_hash] = pc_s
                        self._cache_115_task[info_hash] = {
                            "ts": time.time(), "state": "done"}
                        return res
            except Exception:
                pass
            try:
                for cid in self._115_offline_cids():
                    for pc, dfid, dn in self._115_find_video_on_disk(kw, cid):
                        if not pc or pc == exclude_pc:
                            continue
                        res = self._115_play_pickcode(pc, info_hash)
                        if res.get("url"):
                            self._115_last_fid[info_hash] = dfid
                            self._115_last_name[info_hash] = dn or kw
                            self._cache_115_file[info_hash] = pc
                            self._cache_115_task[info_hash] = {
                                "ts": time.time(), "state": "done"}
                            return res
            except Exception:
                pass
        return None

    def _115_wait_play_or_recover(self, info_hash, magnet, title="",
                                  label="", number="", timeout=None):
        """等待离线完成→取链；超时/取链失败再搜盘兜底（首点不白等）。"""
        budget = self.pan115_play_wait if timeout is None else timeout
        try:
            if budget and budget > 0:
                task2, _wm = self._115_wait_done_task(
                    info_hash, timeout=budget)
                if task2:
                    pick_code, _err = self._115_resolve_task_file(task2)
                    if pick_code:
                        self._cache_115_file[info_hash] = pick_code
                        self._cache_115_task[info_hash] = {
                            "ts": time.time(), "state": "done"}
                        res = self._115_play_or_reoffline(
                            pick_code, info_hash, magnet,
                            title, label, number)
                        if res.get("url"):
                            self._115_offline_ok[info_hash] = True
                            return res
            # 超时或取链失败：等待期间文件可能已入库
            alt = self._115_recover_playable(
                info_hash, magnet, title, label, number)
            if alt:
                return alt
        except Exception:
            pass
        return {"parse": 0, "jx": 0, "url": "", "header": {},
                "msg": "请再次点击进入播放"}

    def _115_play_or_reoffline(self, pick_code, info_hash, magnet,
                               title="", label="", number=""):
        res = self._115_play_pickcode(pick_code, info_hash)
        if res.get("url"):
            return res
        msg0 = _to_text(res.get("msg"))
        # 离线刚完成时 downurl 可能未就绪：同一次点击内短重试，
        # 否则首点必败、第二次才播（典型二次点击根因）。
        dead = any(k in msg0 for k in ("失效", "不存在",
                                       "已删除", "未找到"))
        if not dead:
            for _ in range(3):
                time.sleep(1)
                res = self._115_play_pickcode(pick_code, info_hash)
                if res.get("url"):
                    return res
            msg0 = _to_text(res.get("msg"))
            dead = any(k in msg0 for k in ("失效", "不存在",
                                           "已删除", "未找到"))
        # 取链瞬败：先试盘上其它可播文件，避免直接删任务重提
        alt = self._115_recover_playable(
            info_hash, magnet, title, label, number,
            exclude_pc=pick_code)
        if alt:
            return alt
        # 「提取码」多为瞬时 API 错误，不触发删任务
        if not dead:
            return res
        return self._115_redo_offline(info_hash, magnet,
                                      title, label, number)

    # ==================== 首点快速路径 + 本地桥接 ====================

    def _115_bridge_ok(self):
        return bool(getattr(self, "pan115_bridge", True)) and \
            bool(self.cookie)

    def _115_play_entry(self, magnet, title="", label="", number=""):
        """115 播放统一入口：≤3.5s 快速取链，拿不到就交本地桥接，
        绝不在 playerContent 里干等离线（那正是"二次点击才能播"的根因）。"""
        title = _to_text(title)
        label = _to_text(label)
        number = _to_text(number)
        if not self.cookie:
            return {"parse": 0, "jx": 0, "url": "", "header": {},
                    "msg": "未配置115 Cookie，无法播放"}
        info_hash = self._115_magnet_hash(magnet)
        if not info_hash:
            return {"parse": 0, "jx": 0, "url": "", "header": {},
                    "msg": "无法从磁力中解析 info_hash"}
        if self.enable_offline_monitor:
            self._115_start_monitor()
        res = self._115_play_fast(info_hash, magnet, title, label, number)
        if isinstance(res, dict) and res.get("url"):
            return res
        msg0 = _to_text(res.get("msg")) if isinstance(res, dict) else ""
        # 任务失败/参数问题没必要等待，直接透出（与旧行为一致）
        if "任务失败" in msg0 or "info_hash" in msg0 or "Cookie" in msg0:
            return res
        if self._115_bridge_ok():
            try:
                self._115_submit_now(info_hash, magnet)
            except Exception:
                pass
            return self._115_bridge_result(info_hash, magnet,
                                           title, label, number, "")
        # 提交离线（破冷却、去重），然后立刻返回本地中转地址：
        # App 转圈秒停，由播放器自己连中转等 115 就绪并推流。
        try:
            self._115_submit_now(info_hash, magnet)
        except Exception:
            pass
        relay = self._115_relay_url(info_hash)
        if relay:
            return {"parse": 0, "jx": 0, "playUrl": "", "url": relay,
                    "header": {"User-Agent": PAN115_WEB_UA}}
        # 中转起不来时兜底：在 playerContent 内短轮询直链（旧行为）
        return self._115_play_wait(info_hash, magnet, title, label, number)

    def _115_play_wait(self, info_hash, magnet, title="", label="", number="",
                       wait=None):
        """首点直链等待：轮询缓存/任务/搜盘，最多 wait 秒。
        拿到直链直接返回（播放器无需跳转）；超时返回可读提示。"""
        h = _to_text(info_hash).lower()
        if wait is None:
            wait = float(getattr(self, "pan115_first_wait", PAN115_FIRST_WAIT))
        if magnet:
            try:
                self._115_submit_now(h, magnet)
            except Exception:
                pass
        deadline = time.time() + max(0.0, wait)
        pc_hint = _to_text(self._cache_115_file.get(h)
                           or self._115_disk_get_pc(h) or "")
        while True:
            url, pc_hit = self._115_bridge_probe(h, pc_hint)
            if url:
                self._115_book_async(h, pc_hit)
                self._115_tidy_async(pc_hit, title, label, number)
                rec = self._115_disk_get_url(h) or {}
                ck = _to_text(rec.get("ck") or "")
                if not ck:
                    mem = self._cache_115_url.get(h)
                    if isinstance(mem, dict):
                        ck = _to_text(mem.get("cookie") or "")
                return self._115_result(url, ck) if ck \
                    else {"parse": 0, "jx": 0, "playUrl": "", "url": url,
                          "header": {"User-Agent": PAN115_WEB_UA,
                                     "Cookie": self.cookie,
                                     "Referer": "https://115.com/"}}
            if time.time() >= deadline:
                break
            time.sleep(1.0)
        t = self._cache_115_task.get(h)
        if isinstance(t, dict) and t.get("state") == "failed":
            return {"parse": 0, "jx": 0, "url": "", "header": {},
                    "msg": "115离线任务失败: %s" % (t.get("msg") or "离线下载失败")}
        if isinstance(t, dict) and t.get("state") in ("submitted", "downloading"):
            return {"parse": 0, "jx": 0, "url": "", "header": {},
                    "msg": "115仍在离线（已等待%.0fs），请稍后重试" % wait}
        task = self._115_find_task_safe(h)
        if task:
            done, failed, pct, msg, pc = self._115_task_detail(task)
            if failed:
                return {"parse": 0, "jx": 0, "url": "", "header": {},
                        "msg": "115离线任务失败: %s" % (msg or "离线下载失败")}
            return {"parse": 0, "jx": 0, "url": "", "header": {},
                    "msg": "115离线进行中(%s)，请稍后重试" % (pct or 0)}
        return {"parse": 0, "jx": 0, "url": "", "header": {},
                "msg": "115离线暂未就绪，请稍后重试"}

    def _115_play_fast(self, info_hash, magnet, title="", label="", number=""):
        """首点快速尝试（预算约 3.5s）：只扫缓存/盘上/已完成任务/番号搜盘，
        不等待离线下载；拿不到直链返回 None（交给桥接轮询）。"""
        h = _to_text(info_hash).lower()
        if not h:
            return None
        t0 = time.time()

        def _over():
            return time.time() - t0 > PAN115_FAST_BUDGET

        cached_pc = self._cache_115_file.get(h)
        if cached_pc:
            res = self._115_play_pickcode(cached_pc, h, remember=False)
            if res.get("url"):
                self._115_book_async(h, cached_pc)
                self._115_tidy_async(cached_pc, title, label, number)
                return res
            self._cache_115_file.pop(h, None)
        _mem = self._cache_115_url.get(h)
        if isinstance(_mem, dict) and _mem.get("url") \
                and time.time() < _mem.get("expire", 0):
            return self._115_result(_mem.get("url") or "",
                                    _mem.get("cookie") or "")
        hit_url = self._115_disk_get_url(h)
        if hit_url:
            pc0 = self._115_disk_get_pc(h)
            self._note_115_played(h, pc0)
            if pc0:
                self._115_tidy_async(pc0, title, label, number)
            return self._115_result(hit_url.get("url") or "",
                                    hit_url.get("ck") or "")
        disk_pc = self._115_disk_get_pc(h)
        if disk_pc:
            res = self._115_play_pickcode(disk_pc, h, remember=False)
            if res.get("url"):
                self._115_book_async(h, disk_pc)
                self._115_tidy_async(disk_pc, title, label, number)
                return res
            self._115_disk_drop_pc(h)
        if _over():
            return None
        task = self._115_find_task_safe(h)
        if task:
            done, failed, pct, msg, pc = self._115_task_detail(task)
            if failed:
                return {"parse": 0, "jx": 0, "url": "", "header": {},
                        "msg": "115离线任务失败: %s"
                               % (msg or "离线下载失败")}
            if done:
                # 快路：先直接用任务 pick_code 取链（约 0.2s），
                # 失败再走列目录定位，避免首点把时间耗在多级探测上
                res = None
                tpc = _to_text(pc or task.get("pick_code") or "")
                if tpc:
                    res = self._115_play_pickcode(tpc, h, remember=False)
                    if res.get("url"):
                        self._115_book_async(h, tpc)
                        self._115_tidy_async(tpc, title, label, number)
                        self._cache_115_file[h] = tpc
                        self._cache_115_task[h] = {"ts": time.time(),
                                                   "state": "done"}
                        self._115_offline_ok[h] = True
                        self._115_disk_put(h, pc=tpc,
                                           url=res.get("url"),
                                           ck=(res.get("header") or {}).get(
                                               "Cookie"))
                        return res
                pick_code, err = self._115_resolve_task_file(task)
                if pick_code:
                    res = self._115_play_pickcode(pick_code, h, remember=False)
                    if res.get("url"):
                        self._115_book_async(h, pick_code)
                        self._115_tidy_async(pick_code, title, label, number)
                        self._cache_115_file[h] = pick_code
                        self._cache_115_task[h] = {"ts": time.time(),
                                                   "state": "done"}
                        self._115_offline_ok[h] = True
                        return res
        if _over():
            return None
        kw = number or title
        if kw:
            try:
                pc_s, _err = self._115_pick_from_search(kw)
                if pc_s:
                    res = self._115_play_pickcode(pc_s, h, remember=False)
                    if res.get("url"):
                        self._115_book_async(h, pc_s)
                        sf = _to_text(self._115_search_fid.get(pc_s) or "")
                        if sf:
                            self._115_last_fid[h] = sf
                            self._115_disk_put(h, fid=sf, name=kw)
                        self._115_last_name[h] = kw
                        self._cache_115_file[h] = pc_s
                        self._cache_115_task[h] = {"ts": time.time(),
                                                   "state": "done"}
                        self._115_offline_ok[h] = True
                        return res
            except Exception:
                pass
        return None

    def _115_bridge_url(self, info_hash, payload=None, pc="", hop=0):
        q = {"do": "niuc115", "h": _to_text(info_hash).lower(),
             "r": str(max(0, int(hop)))}
        if _to_text(pc):
            q["pc"] = _to_text(pc)
        if payload:
            try:
                raw = json.dumps(payload, ensure_ascii=False)
                k = base64.urlsafe_b64encode(
                    raw.encode("utf-8")).decode("ascii")
                q["k"] = k.rstrip("=")
            except Exception:
                pass
        port = _safe_int(getattr(self, "pan115_bridge_port",
                                 PAN115_BRIDGE_PORT), PAN115_BRIDGE_PORT)
        return "http://127.0.0.1:%s/proxy?%s" % (
            port, urllib.parse.urlencode(q))

    def _115_bridge_result(self, info_hash, magnet, title="", label="",
                           number="", pc="", header_url=""):
        """返回桥接播放结果：header 带 115 直链所需 UA/Cookie/Referer，
        播放器 302 到 CDN 直链时原样携带，鉴权与直连一致。"""
        if header_url:
            url = _to_text(header_url)
        else:
            payload = None
            if magnet:
                payload = {"m": magnet, "t": _to_text(title),
                           "l": _to_text(label), "n": _to_text(number)}
            url = self._115_bridge_url(info_hash, payload, pc, 0)
        return {"parse": 0, "jx": 0, "playUrl": "", "url": url,
                "header": {"User-Agent": PAN115_WEB_UA,
                           "Cookie": self.cookie,
                           "Referer": "https://115.com/"}}

    @staticmethod
    def _115_bridge_params(param):
        if isinstance(param, str):
            try:
                param = json.loads(param)
            except Exception:
                param = {}
        if not isinstance(param, dict):
            param = {}
        d = {str(k): v for k, v in param.items() if isinstance(k, str)}
        raw = _to_text(d.get("url") or d.get("q") or "")
        if "niuc115" in raw or ("do=" in raw and "h=" in raw):
            qs = raw.split("?", 1)[1] if "?" in raw else raw
            for kv in qs.split("&"):
                if "=" not in kv:
                    continue
                k2, v2 = kv.split("=", 1)
                k2 = urllib.parse.unquote(k2)
                v2 = urllib.parse.unquote(v2)
                if k2 and k2 not in d:
                    d[k2] = v2
        return d

    @staticmethod
    def _115_bridge_payload(d):
        k = _to_text((d or {}).get("k"))
        if not k:
            return {}
        try:
            k2 = k + "=" * (-len(k) % 4)
            raw = base64.urlsafe_b64decode(
                k2.encode("ascii")).decode("utf-8")
            data = json.loads(raw)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    @staticmethod
    def _115_bridge_302(url):
        """返回 302。注意：播放器（ExoPlayer/OkHttp DataSource）默认禁止
        http→https 跨协议重定向，会导致首点一直转圈、第二次点直链才播。
        115 CDN 实测同样支持 http 访问，故对 115 直链降级成 http 再跳转。"""
        u = _to_text(url)
        low = u.lower()
        if low.startswith("https://") and ("115cdn.net" in low
                                           or "115.com" in low):
            u = "http://" + u[len("https://"):]
        return [302, "text/plain", b"", {"Location": u}]

    def _115_bridge_probe(self, info_hash, pc_hint=""):
        """短探测（≤~3s）：新鲜直链缓存 → pickcode 取链 → 已完成任务解析。
        返回 (url, pc)；仍在下载时不打 API（省时保跳内预算）。"""
        h = _to_text(info_hash).lower()
        pc_hint = _to_text(pc_hint)
        if not h and not pc_hint:
            return "", ""
        if h:
            it = self._cache_115_url.get(h)
            if isinstance(it, dict) and time.time() < it.get("expire", 0) \
                    and it.get("url"):
                return it["url"], _to_text(it.get("pickcode"))
            hit = self._115_disk_get_url(h)
            if hit and hit.get("url"):
                return hit["url"], self._115_disk_get_pc(h)
        t = self._cache_115_task.get(h) if h else None
        downloading = isinstance(t, dict) and t.get("state") in (
            "submitted", "downloading") and \
            time.time() - float(t.get("ts") or 0) < 12
        pc = pc_hint
        if h and not pc:
            pc = _to_text(self._cache_115_file.get(h))
        if not pc:
            pc = self._115_disk_get_pc(h) if h else ""
        if pc:
            res = self._115_play_pickcode(pc, h, remember=False)
            if res.get("url"):
                if h:
                    self._cache_115_file[h] = pc
                    self._cache_115_task[h] = {"ts": time.time(),
                                               "state": "done"}
                return res["url"], pc
        if downloading or not h:
            return "", ""
        task = self._115_find_task_safe(h)
        if task:
            done, failed, pct, msg, tpc = self._115_task_detail(task)
            if failed:
                self._cache_115_task[h] = {"ts": time.time(),
                                           "state": "failed", "msg": msg}
                return "", ""
            if done:
                pick_code, err = self._115_resolve_task_file(task)
                if pick_code:
                    res = self._115_play_pickcode(pick_code, h,
                                                  remember=False)
                    if res.get("url"):
                        self._cache_115_file[h] = pick_code
                        self._cache_115_task[h] = {"ts": time.time(),
                                                   "state": "done"}
                        return res["url"], pick_code
        return "", ""

    def _115_relay_url(self, info_hash):
        """返回本地中转播放地址 http://127.0.0.1:<port>/niuc115/<hash>。
        playerContent 立刻返回这个地址，App 转圈秒停；播放器自己连上后由
        中转服务等 115 就绪并以 200/206 推流。"""
        h = _to_text(info_hash).lower()
        if not h:
            return ""
        base = _p115_relay_base(self)
        if not base:
            return ""
        return "%s/niuc115/%s" % (base, h)

    def _115_relay_fetch(self, url, cookie, range_header):
        """中转拉流：带 cookie/UA/Range 请求 115 CDN，返回流式 response。"""
        self._115_require()
        headers = {
            "User-Agent": PAN115_WEB_UA,
            "Referer": "https://115.com/",
            "Accept": "*/*",
        }
        if cookie:
            headers["Cookie"] = cookie
        if range_header:
            headers["Range"] = range_header
        return self.session.get(url, headers=headers, stream=True,
                                timeout=60)

    def _115_prewarm_urls(self, pairs):
        """详情页构建时后台预热已离线集的直链：只做取链+落缓存，不记账。
        这样首点直接命中 _cache_115_file/_115_file_url_cache，连 downurl 那
        ~0.4s 也省掉。数量受 pan115_prewarm_count 限制，避免过多请求触发风控；
        已在缓存/磁盘里的跳过，重复打开详情也不会重复请求。"""
        if not pairs:
            return
        try:
            cap = int(getattr(self, "pan115_prewarm_count", 3) or 0)
        except Exception:
            cap = 3
        if cap <= 0:
            return
        todo = []
        seen = set()
        for item in pairs:
            try:
                h, pc = item[0], item[1]
            except Exception:
                continue
            h = _to_text(h).lower()
            pc = _to_text(pc)
            if not h or not pc or h in seen:
                continue
            seen.add(h)
            if self._cache_115_file.get(h):
                continue
            if self._115_disk_get_url(h):
                continue
            mem = self._cache_115_url.get(h)
            if isinstance(mem, dict) and mem.get("url") \
                    and time.time() < mem.get("expire", 0):
                continue
            todo.append((h, pc))
            if len(todo) >= cap:
                break
        if not todo:
            return

        def _job():
            for h, pc in todo:
                try:
                    # 详情页带来的 pc 常是“任务级” pickcode，downurl 取不到链；
                    # 播放时真正的文件级 pc 要经 _115_resolve_task_file 解析。
                    # 预热照同样逻辑先在后台把文件级 pc 解析出来并取链落缓存，
                    # 首点就能直接命中，省掉这次目录解析 + downurl。
                    file_pc = pc
                    url, ck, err = self._115_resolve_url(file_pc)
                    if not url:
                        task = self._115_find_task_safe(h)
                        if task:
                            file_pc, _e = self._115_resolve_task_file(task)
                            if file_pc and file_pc != pc:
                                url, ck, err = self._115_resolve_url(file_pc)
                    if not url:
                        continue
                    # 只种 _cache_115_file（不种 _cache_115_url）：让首点仍走
                    # _115_play_pickcode 分支，从而正常触发删除链记账。
                    self._cache_115_file[h] = file_pc
                    self._cache_115_task[h] = {"ts": time.time(),
                                               "state": "done"}
                    self._115_disk_put(h, pc=file_pc, url=url, ck=ck)
                except Exception:
                    continue

        try:
            threading.Thread(target=_job, daemon=True).start()
        except Exception:
            pass

    def _115_bridge_serve(self, param):
        """本地桥接：do=niuc115。每跳 ≤~6s，就绪 302→CDN 直链；
        未就绪 302 自跳（r+1）让播放器继续等，替代"请再次点击"。"""
        d = self._115_bridge_params(param)
        h = _to_text(d.get("h")).lower()
        pc0 = _to_text(d.get("pc") or "")
        if not h and not pc0:
            return [503, "text/plain", "115桥接参数缺失".encode("utf-8"), {}]
        if not self.cookie:
            return [503, "text/plain",
                    "未配置115 Cookie".encode("utf-8"), {}]
        payload = self._115_bridge_payload(d)
        magnet = _to_text(payload.get("m") or "")
        title = _to_text(payload.get("t") or "")
        label = _to_text(payload.get("l") or "")
        number = _to_text(payload.get("n") or "")
        hop = _safe_int(d.get("r"), 0)
        try:
            if self.enable_offline_monitor:
                self._115_start_monitor()
            url, pc_hit = self._115_bridge_probe(h, pc0)
            if url:
                self._115_book_async(h, pc_hit)
                self._115_tidy_async(pc_hit, title, label, number)
                return self._115_bridge_302(url)
            if magnet:
                self._115_submit_now(h, magnet)
            deadline = time.time() + PAN115_BRIDGE_HOP_WAIT
            while time.time() < deadline:
                time.sleep(0.5)
                url, pc_hit = self._115_bridge_probe(h, "")
                if url:
                    self._115_book_async(h, pc_hit)
                    self._115_tidy_async(pc_hit, title, label, number)
                    return self._115_bridge_302(url)
            max_hops = _safe_int(
                getattr(self, "pan115_bridge_hops",
                        PAN115_BRIDGE_MAX_HOPS), PAN115_BRIDGE_MAX_HOPS)
            if hop >= max_hops:
                waited = int(hop * 1.7)
                return [503, "text/plain",
                        ("115离线仍未完成（已等待约%d秒），请稍后再试"
                         % waited).encode("utf-8"), {}]
            if hop and hop % 6 == 0:
                self._115_recover_async(h, magnet, title, label, number)
            nxt = self._115_bridge_url(
                h, payload if magnet else None, pc0, hop + 1)
            return self._115_bridge_302(nxt)
        except Exception as e:
            return [503, "text/plain",
                    ("115桥接异常: %s" % e).encode("utf-8"), {}]

    def _115_book_async(self, info_hash, pickcode):
        """桥接成功后的播放记账（删上一部/落盘），异步做避免拖长跳内时间。"""
        h = _to_text(info_hash).lower()
        pc = _to_text(pickcode)
        if not h and not pc:
            return

        def _job():
            try:
                self._note_115_played(h, pc)
            except Exception:
                pass

        try:
            threading.Thread(target=_job, daemon=True).start()
        except Exception:
            pass

    def _115_submit_now(self, h, magnet):
        """异步提交离线（显式点击意图，破冷却；去重防重复提交）。"""
        h = _to_text(h).lower()
        if not h or not magnet:
            return

        def _job():
            try:
                if self._cache_115_url.get(h) \
                        or self._cache_115_file.get(h) \
                        or self._115_disk_get_pc(h) \
                        or self._115_disk_get_url(h):
                    return
                t = self._cache_115_task.get(h)
                if isinstance(t, dict) and t.get("state") in (
                        "submitted", "downloading", "resolving", "done"):
                    return
                with self._offline_lock:
                    if h in self._offline_pending:
                        return
                    self._offline_pending.add(h)
                try:
                    task = self._115_find_task_safe(h)
                    if task:
                        return
                    self._115_last_submit[h] = 0
                    ok, _e = self._115_offline_add(magnet)
                    self._115_last_submit[h] = time.time()
                    self._115_invalidate_task_list()
                    if ok:
                        self._cache_115_task[h] = {"ts": time.time(),
                                                   "state": "submitted"}
                finally:
                    with self._offline_lock:
                        self._offline_pending.discard(h)
            except Exception:
                pass

        try:
            threading.Thread(target=_job, daemon=True).start()
        except Exception:
            pass

    def _115_recover_async(self, h, magnet, title="", label="", number=""):
        """桥接期间每 6 跳兜底：搜盘重试，任务消失则重新提交离线。"""
        h = _to_text(h).lower()

        def _job():
            try:
                alt = self._115_recover_playable(h, magnet, title, label,
                                                 number)
                if isinstance(alt, dict) and alt.get("url"):
                    return
                if not magnet:
                    return
                task = self._115_find_task_safe(h)
                if task:
                    return
                self._115_last_submit[h] = 0
                ok, _e = self._115_offline_add(magnet)
                self._115_last_submit[h] = time.time()
                self._115_invalidate_task_list()
                if ok:
                    self._cache_115_task[h] = {"ts": time.time(),
                                               "state": "submitted"}
            except Exception:
                pass

        try:
            threading.Thread(target=_job, daemon=True).start()
        except Exception:
            pass

    def _115_tidy_async(self, pickcode, title="", label="", number=""):
        pc = _to_text(pickcode)
        if not pc or not (number or title):
            return

        def _job():
            try:
                self._115_tidy_pc(pc, title, label, number)
            except Exception:
                pass

        try:
            threading.Thread(target=_job, daemon=True).start()
        except Exception:
            pass

    def _115_search(self, keyword, page=1):
        self._115_require()
        page = max(1, _safe_int(page, 1))
        params = {
            "search_value": keyword,
            "type": 4,
            "offset": (page - 1) * PAN115_SEARCH_LIMIT,
            "limit": PAN115_SEARCH_LIMIT,
            "date": "",
            "aid": 1,
            "cid": 0,
            "pick_code": "",
            "source": "",
            "format": "json",
        }
        r = self.session.get("https://webapi.115.com/files/search",
                             params=params,
                             headers=self._115_headers(
                                 _PAN115_SEARCH_HEADERS),
                             timeout=20)
        data = _115_json(r.text, {})
        lst = data.get("data") if isinstance(data.get("data"), list) else []
        return {"list": lst, "count": _safe_int(data.get("count"), len(lst))}

    def _115_pick_from_disk(self, key):
        """搜盘 911/空结果时的目录遍历兜底：按番号找已命名视频。"""
        key = _to_text(key or "").strip()
        if not key:
            return "", "任务名称为空"
        key_low = key.lower()
        is_code = bool(re.match(
            r"^[A-Za-z]{2,12}[-_]?\d{2,8}$", key))

        def _match(name):
            n = _to_text(name or "")
            if not n:
                return False
            nl = n.lower()
            if is_code:
                return bool(re.match(
                    r"^%s(?:[-_\s]|$)" % re.escape(key_low), nl)) \
                    or key_low in nl
            return key_low in nl

        found = []

        def _walk(cid, depth):
            if depth > 4 or not cid or len(found) >= 8:
                return
            try:
                items = self._115_list_dir(cid)
            except Exception:
                return
            if not isinstance(items, list):
                return
            for it in items:
                if not isinstance(it, dict):
                    continue
                try:
                    fc = _safe_int(it.get("fc"), -1)
                    fid = _to_text(
                        it.get("fid") or it.get("cid") or "")
                    name = _to_text(
                        it.get("n") or it.get("name") or "")
                    pc = _to_text(
                        it.get("pc") or it.get("pick_code") or "")
                    if fc == 0:
                        if name and name not in (
                                "云下载", "最近接收",
                                "alist-tvbox-offline",
                                "alist-tvbox-temp"):
                            _walk(fid, depth + 1)
                        continue
                    if (fc == 1 and fid and pc and _match(name)
                            and self.isVideoFormat(name)):
                        if not any(k in name.lower()
                                   for k in PAN115_SKIP_KEYWORDS):
                            found.append({
                                "name": name, "pc": pc, "fid": fid,
                                "size": _safe_int(
                                    it.get("s") or it.get("size"))})
                except Exception:
                    continue

        roots = []
        try:
            cr = self._115_cloud_root()
            if cr:
                roots.append(cr)
        except Exception:
            pass
        try:
            roots.extend(self._115_offline_cids())
        except Exception:
            pass
        # noname/look 挂 root 下、不在 offline_cids，须扫 root 子目录
        try:
            for it in self._115_list_dir("0"):
                if not isinstance(it, dict):
                    continue
                if _safe_int(it.get("fc"), -1) != 0:
                    continue
                cid = _to_text(it.get("fid") or it.get("cid") or "")
                name = _to_text(it.get("n") or it.get("name") or "")
                if cid and name not in (
                        "云下载", "最近接收",
                        "alist-tvbox-offline", "alist-tvbox-temp"):
                    roots.append(cid)
        except Exception:
            pass

        seen = set()
        for cid in roots:
            if cid and cid not in seen:
                seen.add(cid)
                _walk(cid, 0)

        if not found:
            return "", "网盘中未找到视频文件"
        exact = [c for c in found if key_low in c["name"].lower()]
        if exact:
            found = exact
        found.sort(key=lambda c: c.get("size") or 0, reverse=True)
        try:
            if found[0].get("fid"):
                self._115_search_fid[found[0]["pc"]] = found[0]["fid"]
        except Exception:
            pass
        return found[0]["pc"], ""

    def _115_pick_from_search(self, keyword):
        key = _to_text(keyword)
        if not key:
            return "", "任务名称为空"
        rows = []
        search_err = ""
        try:
            data = self._115_search(key)
            rows = data.get("list") or []
        except Exception as e:
            search_err = "搜索失败: %s" % e
        vids = []
        for it in rows:
            try:
                if _safe_int(it.get("fc"), 0) != 1:
                    continue
                name = _to_text(it.get("n") or it.get("name"))
                pc = _to_text(it.get("pc") or it.get("pick_code")
                              or it.get("pickcode"))
                if not name or not pc:
                    continue
                if not self.isVideoFormat(name):
                    continue
                vids.append({"name": name, "pc": pc,
                             "fid": _to_text(it.get("fid") or it.get("cid")),
                             "size": _safe_int(it.get("s") or it.get("size"))})
            except Exception:
                continue
        if not vids:
            # search 911/空：目录遍历兜底（/files 比 /files/search 更稳）
            try:
                pc_d, err_d = self._115_pick_from_disk(key)
                if pc_d:
                    return pc_d, ""
            except Exception:
                pass
            return "", search_err or "网盘中未找到视频文件"
        filtered = [c for c in vids
                    if not any(k in c["name"].lower()
                               for k in PAN115_SKIP_KEYWORDS)]
        if filtered:
            vids = filtered
        key_low = key.lower()
        exact = [c for c in vids if key_low in c["name"].lower()]
        if exact:
            vids = exact
        vids.sort(key=lambda c: c.get("size") or 0, reverse=True)
        try:
            # 搜索命中的文件也记下 fid，避免这条路径完全不进删除队列
            if vids[0].get("fid"):
                self._115_search_fid[vids[0]["pc"]] = vids[0]["fid"]
        except Exception:
            pass
        return vids[0]["pc"], ""

    def _115_hist_path(self):
        # 关键修复：绝不能用整个 cookie 算状态文件名！
        # 115 的 SEID/CID 是会话级的，每次登录/刷新都会变，
        # cookie 一变 -> 状态文件名变 -> 读到的永远是空文件 ->
        # last 永远为空 -> "播下一个删上一个"永远不触发。
        # 光鸭用设备名算 hash，所以一直正常。这里改用 UID（账号唯一且稳定）。
        fp = self._115_stable_key()
        try:
            return os.path.join(tempfile.gettempdir(),
                                ".niucav_115_hist_%s.json" % fp)
        except Exception:
            return ""

    def _115_stable_key(self):
        """跨会话稳定的标识：优先 UID（账号固定），退回主机名。
        绝不含 SEID/CID（会话级，会刷新）。"""
        seed = ""
        try:
            m = re.search(r"(?:^|;\s*)UID=([^;]+)", _to_text(self.cookie))
            if m:
                seed = m.group(1).strip()
        except Exception:
            seed = ""
        if not seed:
            try:
                import socket as _sk
                seed = _sk.gethostname()
            except Exception:
                seed = "115"
        return hashlib.md5(seed.encode("utf-8")).hexdigest()[:8]

    def _115_load_state(self):
        p = self._115_hist_path()
        if not p:
            return {}
        try:
            with open(p, "r", encoding="utf-8") as fp:
                d = json.load(fp)
            return d if isinstance(d, dict) else {}
        except Exception:
            return {}

    def _115_save_state(self, st):
        p = self._115_hist_path()
        if not p:
            return
        try:
            with open(p, "w", encoding="utf-8") as fp:
                json.dump(st, fp)
        except Exception:
            pass

    def _115_safe_code_ok(self):
        code = _to_text(getattr(self, "_115_safe_code", ""))
        if not code or getattr(self, "_115_safe_code_dead", False):
            return ""
        if not re.fullmatch(r"\d{1,6}", code):
            return ""
        return code.zfill(6)

    def _rb_list_115(self):
        try:
            self._115_require()
            r = self.session.get("https://webapi.115.com/rb",
                                 params={"aid": 7, "cid": 0,
                                         "offset": 0, "limit": 100},
                                 headers=self._115_headers({}), timeout=20)
        except Exception:
            return []
        d = _115_json(r.text, {})
        out = []
        for it in (d.get("data") or []):
            rid = _to_text(it.get("id"))
            nm = _to_text(it.get("file_name") or it.get("n"))
            if rid and nm:
                out.append({"rid": rid, "name": nm,
                            "dtime": _safe_int(it.get("dtime"))})
        return out

    def _purge_115_recycle(self, name):
        code = self._115_safe_code_ok()
        nm = _to_text(name)
        if not code or not nm:
            return False
        if getattr(self, "_115_purge_off", False):
            return False
        try:
            cand = [x for x in self._rb_list_115() if x["name"] == nm]
        except Exception:
            cand = []
        if not cand:
            # 只等一次，避免每次换片都在播放线程里干等 4 秒
            try:
                time.sleep(0.8)
                cand = [x for x in self._rb_list_115() if x["name"] == nm]
            except Exception:
                cand = []
        if not cand:
            self._115_purge_miss = getattr(self, "_115_purge_miss", 0) + 1
            if self._115_purge_miss >= 3:
                self._115_purge_off = True
                try:
                    print("[115] 回收站里一直查不到同名文件，本次会话跳过"
                          "彻底删除（文件仍在回收站，15 天后自动清空）。"
                          "如需彻底删除，请在 115 后台设置安全密钥并配置 "
                          "p115SafeCode。")
                except Exception:
                    pass
            return False
        cand.sort(key=lambda x: x["dtime"], reverse=True)
        rid = cand[0]["rid"]
        try:
            r = self.session.post("https://webapi.115.com/rb/clean",
                                  data={"rid[0]": rid, "password": code},
                                  headers=self._115_headers({}), timeout=20)
        except Exception:
            return False
        d = _115_json(r.text, {})
        if d.get("state"):
            return True
        err = _to_text(d.get("error"))
        if "安全密钥" in err or "密钥" in err or "密码" in err:
            self._115_safe_code_dead = True
            try:
                print("[115] 安全密钥不对（%s），已停用彻底删除；"
                      "文件留在回收站，15 天后自动清空" % err)
            except Exception:
                pass
            return False
        try:
            time.sleep(1.2)
            r = self.session.post("https://webapi.115.com/rb/clean",
                                  data={"rid[0]": rid, "password": code},
                                  headers=self._115_headers({}), timeout=20)
            return bool(_115_json(r.text, {}).get("state"))
        except Exception:
            return False

    def _delete_115_file(self, fid, name=""):
        if not fid:
            return False
        err = ""
        try:
            self._115_require()
            r = self.session.post("https://webapi.115.com/rb/delete",
                                  data={"fid[0]": fid},
                                  headers=self._115_headers({}),
                                  timeout=20)
            d = _115_json(r.text, {})
            ok = bool(d.get("state"))
            err = _to_text(d.get("error") or d.get("msg"))
        except Exception:
            return False
        if not ok and ("已删除" in err or "不存在" in err):
            # 目标早就不在了，也算删成功，避免卡在死 fid 上反复重试。
            ok, name = True, ""
        if ok and name:
            try:
                self._purge_115_recycle(name)
            except Exception:
                pass
        return ok

    def _delete_115_task(self, info_hash):
        h = _to_text(info_hash).lower()
        if not h:
            return
        try:
            self._115_require()
            self.session.post("https://115.com/web/lixian/?ct=lixian&ac=task_del",
                              data={"hash[0]": h},
                              headers=self._115_headers(_PAN115_LIXIAN_HEADERS),
                              timeout=15)
        except Exception:
            pass

    def _115_forget(self, info_hash):
        h = _to_text(info_hash)
        if not h:
            return
        try:
            pcs = set()
            for _src in (self._cache_115_file.get(h),
                         self._cache_115_file.get(h.lower()),
                         (self._115_disk_data.get("pc") or {}).get(h),
                         (self._115_disk_data.get("pc") or {}).get(h.lower())):
                _pc = _to_text(_src)
                if _pc:
                    pcs.add(_pc)
            for _pc in pcs:
                self._115_file_url_cache.pop(_pc, None)
            for _k in {h, h.lower()}:
                self._cache_115_file.pop(_k, None)
                self._cache_115_url.pop(_k, None)
                self._cache_115_task.pop(_k, None)
                self._115_last_fid.pop(_k, None)
            for _k in {h, h.lower()}:
                self._115_disk_data["pc"].pop(_k, None)
                self._115_disk_data["u"].pop(_k, None)
                # 一起清掉 fid/名字，否则下次播放会拿着"已删除的 fid"
                # 继续进删除队列，链路就卡死了。
                self._115_disk_data["f"].pop(_k, None)
                self._115_disk_data["n"].pop(_k, None)
            for _pc in [k for k, v in self._115_pc_hash.items()
                        if _to_text(v) in {h, h.lower()}]:
                self._115_pc_hash.pop(_pc, None)
                self._115_pc_fid.pop(_pc, None)
                self._115_pc_name.pop(_pc, None)
            self._115_disk_flush()
        except Exception:
            pass

    def _remember_115(self, fid, info_hash, name=""):
        cur = _to_text(fid)
        if not cur:
            return
        delay = max(0, _safe_int(getattr(self, "_115_delay_delete",
                                         P115_DELAY_DELETE),
                                 P115_DELAY_DELETE))
        try:
            with self._115_hist_lock:
                st = self._115_load_state()
                pending = [x for x in (st.get("pending") or [])
                           if isinstance(x, dict)
                           and _to_text(x.get("fid")) not in ("", cur)]
                last = _to_text(st.get("last"))
                if last and last != cur and \
                        not any(_to_text(x.get("fid")) == last for x in pending):
                    pending.append({"fid": last,
                                    "h": _to_text(st.get("last_h")),
                                    "name": _to_text(st.get("last_name")),
                                    "due": int(time.time()) + delay})
                self._115_save_state({"last": cur,
                                      "last_h": _to_text(info_hash),
                                      "last_name": _to_text(name),
                                      "pending": pending[:10]})
        except Exception:
            pass
        # 换片即删：同步清掉已切换走的旧片，不依赖短进程里活不到的后台线程。
        # pending 里只含 last(上一部)，当前 cur 已被排除，同步删除不会误删在播的。
        # delay=0（默认）时 force=True 立即删；显式配了 p115DelayDelete 才按秒等。
        self._flush_115(force=delay <= 0)
        if delay > 0:
            try:
                threading.Thread(target=self._flush_later_115,
                                 args=(delay,), daemon=True).start()
            except Exception:
                pass

    def _flush_later_115(self, delay):
        try:
            time.sleep(delay + 1)
        except Exception:
            return
        self._flush_115()

    def _flush_115(self, force=False):
        due = []
        try:
            with self._115_hist_lock:
                st = self._115_load_state()
                pending = [x for x in (st.get("pending") or [])
                           if isinstance(x, dict)]
                now = time.time()

                def _expired(x):
                    return force or _safe_int(x.get("due")) <= now

                try:
                    _keep_n = max(0, _safe_int(
                        getattr(self, "_115_keep_prev", 0), 0))
                except Exception:
                    _keep_n = 0
                _keep_n = min(_keep_n, len(pending))
                _protect = ({id(y) for y in pending[-_keep_n:]}
                            if (_keep_n and not force) else set())
                due = [x for x in pending
                       if id(x) not in _protect and _expired(x)]
                if due:
                    _due_ids = {id(y) for y in due}
                    st["pending"] = [x for x in pending
                                     if id(x) not in _due_ids]
                    self._115_save_state(st)
        except Exception:
            return 0
        n, done, retry = 0, set(), []
        for x in due:
            fid = _to_text(x.get("fid"))
            if not fid or fid in done:
                continue
            done.add(fid)
            if self._delete_115_file(fid, _to_text(x.get("name"))):
                n += 1
                h = _to_text(x.get("h"))
                if h and not h.startswith("pc:"):
                    self._delete_115_task(h)
                    self._115_forget(h)
            else:
                # 删除失败（风控/网络抖动）不要直接丢弃，隔一会儿重试，
                # 最多 3 次，否则这一部就永远留在云下载里了。
                att = _safe_int(x.get("att"), 0) + 1
                if att < 3:
                    x["att"] = att
                    x["due"] = int(time.time()) + 30
                    retry.append(x)
        if retry:
            try:
                with self._115_hist_lock:
                    st2 = self._115_load_state()
                    pend = [y for y in (st2.get("pending") or [])
                            if isinstance(y, dict)]
                    known = {_to_text(y.get("fid")) for y in pend}
                    for x2 in retry:
                        if _to_text(x2.get("fid")) not in known:
                            pend.append(x2)
                    st2["pending"] = pend[:10]
                    self._115_save_state(st2)
            except Exception:
                pass
        if n:
            try:
                print("[115] 删除上一部", n, "个")
            except Exception:
                pass
        return n

    def _115_hash_of_pc(self, pickcode):
        """反查 pickcode 对应的 info_hash（内存优先，再翻磁盘缓存）。"""
        pc = _to_text(pickcode)
        if not pc:
            return ""
        h = self._115_pc_hash.get(pc)
        if h:
            return h
        try:
            for k, v in (self._115_disk_data.get("pc") or {}).items():
                if _to_text(v) == pc:
                    self._115_pc_hash[pc] = k
                    return k
        except Exception:
            pass
        return ""

    def _115_fid_of_pc(self, pickcode):
        """按 pickcode 在网盘（云下载目录及其子目录）里定位所属 fid。
        返回 (fid, name)，找不到返回 ("", "")。用于 fid 丢失时的兜底。"""
        pc = _to_text(pickcode)
        if not pc:
            return "", ""
        hit = self._115_pc_fid.get(pc)
        if hit:
            return hit, _to_text(self._115_pc_name.get(pc))
        try:
            for cid in self._115_offline_cids():
                items = [x for x in self._115_list_dir(cid)
                         if isinstance(x, dict)]
                for it in items:
                    if _to_text(it.get("pc")) != pc:
                        continue
                    fid = _to_text(it.get("fid") or it.get("cid"))
                    if fid:
                        self._115_pc_fid[pc] = fid
                        self._115_pc_name[pc] = _to_text(
                            it.get("n") or it.get("name"))
                        return fid, _to_text(it.get("n") or it.get("name"))
                for it in items:
                    fid = _to_text(it.get("fid") or it.get("cid"))
                    if not fid or _safe_int(it.get("fc"), -1) != 0:
                        continue
                    for sub in self._115_list_dir(fid):
                        if not isinstance(sub, dict):
                            continue
                        if _to_text(sub.get("pc")) != pc:
                            continue
                        self._115_pc_fid[pc] = fid
                        self._115_pc_name[pc] = _to_text(
                            it.get("n") or it.get("name"))
                        return fid, self._115_pc_name[pc]
        except Exception:
            pass
        return "", ""

    def _115_pickcode_of_cdn_url(self, url):
        """从 115 CDN 直链里提取 pickcode。
        直链形如 https://cdnfhnfile.115cdn.net/.../10.mp4?...&d=vip-<uid>-<pickcode>-1-0&...
        播放器常把解析好的直链缓存进播放列表，下次点播直接拿这条 http 地址，
        不再回脚本 → 删除链永远不触发。这里把直链里的 pickcode 抠出来。"""
        u = _to_text(url)
        if not u or "115cdn.net" not in u:
            return ""
        try:
            from urllib.parse import urlparse, parse_qs
            q = parse_qs(urlparse(u).query)
            d = (q.get("d") or [""])[0]
            parts = [x for x in d.split("-") if x]
            # vip-<uid>-<pickcode>-<...>  pickcode 是第 3 段（index 2）
            for seg in parts:
                if seg.startswith("vip") or seg.isdigit():
                    continue
                if len(seg) >= 12 and re.match(r"^[a-z0-9]+$", seg):
                    return seg
        except Exception:
            pass
        return ""

    def _115_cdn_path(self):
        # 落盘的 CDN直链 pickcode -> 文件夹 fid/hash 映射（照光鸭 _gy_cdn_path）。
        # 稳定 key 用 UID（SEID/CID 会话级会变），跨进程可读。
        try:
            return os.path.join(tempfile.gettempdir(),
                                ".niucav_115_cdn_%s.json" % self._115_stable_key())
        except Exception:
            return ""

    def _115_cdn_load(self):
        p = self._115_cdn_path()
        if not p:
            return {}
        try:
            with open(p, "r", encoding="utf-8") as fp:
                d = json.load(fp)
            return d if isinstance(d, dict) else {}
        except Exception:
            return {}

    def _115_cdn_save(self, data):
        p = self._115_cdn_path()
        if not p:
            return
        try:
            with open(p, "w", encoding="utf-8") as fp:
                json.dump(data, fp)
        except Exception:
            pass

    def _115_cdn_get(self, pc):
        pc = _to_text(pc)
        if not pc:
            return None
        rec = self._cache_cdn_115.get(pc)
        if rec:
            return rec
        rec = self._115_cdn_load().get(pc)
        if isinstance(rec, dict):
            self._cache_cdn_115[pc] = rec
            return rec
        return None

    def _115_cdn_put(self, pc, rec):
        pc = _to_text(pc)
        if not pc or not isinstance(rec, dict):
            return
        self._cache_cdn_115[pc] = rec
        try:
            data = self._115_cdn_load()
            data[pc] = rec
            if len(data) > 200:
                data = dict(sorted(
                    data.items(),
                    key=lambda kv: _safe_int((kv[1] or {}).get("ts"), 0),
                    reverse=True)[:200])
            self._115_cdn_save(data)
        except Exception:
            pass

    def _note_115_cdn_link(self, url, pickcode, folder_fid="", info_hash=""):
        """生成直链时记下 pickcode -> 本部文件夹 fid/hash（落盘）。
        与光鸭 _note_cdn_link 对齐：播放器缓存直链回来、跨进程、
        目录被风控时都能靠这张表反查到部，删除链不再断。"""
        try:
            pc = _to_text(pickcode)
            if not pc:
                return
            folder = _to_text(folder_fid)
            hh = _to_text(info_hash).lower()
            self._115_cdn_put(pc, {"folder": folder, "h": hh,
                                   "ts": int(time.time())})
        except Exception:
            pass

    def note_from_cdn_url(self, url):
        """播放器拿缓存的 115 直链回来点播时，用它补触发删除链。
        完全照光鸭：先查落盘映射反查 pickcode->folder/hash，再走统一入口
        _note_115_played 实时查当前任务取真实 fid，避免静态旧 folder 导致
        cur==last 不删。返回 True 表示成功记下本集并触发了删上一部。"""
        try:
            pc = self._115_pickcode_of_cdn_url(url)
            if not pc:
                return False
            rec = self._115_cdn_get(pc) or {}
            folder = _to_text(rec.get("folder"))
            h = _to_text(rec.get("h"))
            # 没落盘映射（老进程生成的直链）才按 pickcode 扫目录兜底
            if not folder:
                hit = self._115_pc_fid.get(pc)
                if hit:
                    folder = hit
            if not folder:
                folder, _ = self._115_fid_of_pc(pc)
            if not folder and not h:
                return False
            if not h:
                h = self._115_hash_of_pc(pc) or ("pc:" + pc)
            # 走统一入口（与光鸭 _note_gy_played 对齐）
            self._note_115_played(h, pc, fallback_fid=folder)
            return True
        except Exception:
            return False

    def _note_115_played(self, info_hash="", pickcode="", fallback_fid=""):
        """记住本次播放的 fid 并排删上一部——完全照抄光鸭 _play_task 的模式：
        光鸭播放成功时是从【当前任务对象】实时取文件夹 fid，从不按 hash 读缓存。
        115 原来按 info_hash 读 _115_last_fid 缓存，重复视频 hash 相同就拿到旧 fid，
        cur==last 于是一部都不删。这里改成：先按 hash 实时查当前任务拿 file_id，
        查不到再用 pickcode 反查，再退回 CDN 落盘映射的 folder（fallback_fid），
        最后才退回缓存。这样每次换片（含重复片）都能拿到"这一部"的真实 fid，
        删除链路和光鸭一致。"""
        h = _to_text(info_hash).lower()
        if not h and pickcode:
            h = "pc:" + _to_text(pickcode)
        if not h:
            return

        fid, nm = "", ""
        # ① 光鸭模式：按 hash 实时查当前任务，从任务里直接取 file_id
        if not h.startswith("pc:"):
            try:
                task = self._115_find_task_safe(h, ttl=0)
                if isinstance(task, dict):
                    fid = _to_text(task.get("file_id"))
                    nm = _to_text(task.get("name"))
            except Exception:
                fid, nm = "", ""
        # ② 任务查不到时，按 pickcode 反查所属文件夹
        if not fid and pickcode:
            try:
                fid, nm2 = self._115_fid_of_pc(pickcode)
                if nm2 and not nm:
                    nm = nm2
            except Exception:
                fid = ""
        # ③ CDN 直链回调传来的 folder（落盘映射反查结果），实时查/扫目录都失败时兜底
        if not fid and fallback_fid:
            fid = _to_text(fallback_fid)
        # ④ 最后才退回本地缓存（旧行为，仅兜底）
        if not fid:
            fid = self._115_last_fid.get(h) or self._115_disk_get_fid(h)
            nm = nm or self._115_last_name.get(h) or _to_text(
                (self._115_disk_data.get("n") or {}).get(h))
        if not fid:
            return
        self._115_last_fid[h] = fid
        self._115_last_name[h] = nm
        self._115_disk_put(h, fid=fid, name=nm)
        try:
            self._remember_115(fid, h, nm)
        except Exception:
            pass

    def _115_pick_in_dir(self, fid):
        """列 115 目录，按体积取最大的视频文件（正片），过滤广告小文件。
        与 6 盘 _p6_pick_video / _pick_in_dir 同逻辑。"""
        subs = self._115_list_dir(fid)
        vids = []
        for s in subs:
            if not isinstance(s, dict):
                continue
            sn = _to_text(s.get("n") or s.get("name"))
            pc = _to_text(s.get("pc"))
            if not pc or not sn:
                continue
            if not self.isVideoFormat(sn):
                continue
            if any(k in sn.lower() for k in PAN115_SKIP_KEYWORDS):
                continue
            vids.append((_safe_int(s.get("s"), 0), pc))
        if not vids:
            return ""
        vids.sort(key=lambda x: x[0], reverse=True)
        return vids[0][1]

    def _115_resolve_task_file(self, task):
        name = _to_text(task.get("name"))
        info_hash = _to_text(task.get("info_hash")).lower()
        file_id = _to_text(task.get("file_id"))
        pick_code = _to_text(task.get("pick_code"))
        try:
            if info_hash and file_id:
                self._115_last_fid[info_hash] = file_id
                self._115_disk_put(info_hash, fid=file_id, name=name)
            if info_hash and name:
                self._115_last_name[info_hash] = name
        except Exception:
            pass

        if file_id:
            pc = self._115_pick_in_dir(file_id)
            if pc:
                # pick_in_dir 可能返回无法取链的坏 pc（ABF-240 实测
                # task.pc 取链「未发现下载链接」，可用文件在搜盘另一 pc）：
                # 先验链，失败则继续走 pick_code / name 搜索，避免首点撞死。
                url0, _ck0, _err0 = self._115_resolve_url(pc)
                if url0:
                    return pc, ""
            if pick_code:
                url, _ck, _err = self._115_resolve_url(pick_code)
                if url:
                    return pick_code, ""
        if pick_code:
            url, _ck, _err = self._115_resolve_url(pick_code)
            if url:
                return pick_code, ""
        if name:
            # pick_from_search 返回 (pc, err)，必须解包；
            # 否则 pc 变成元组、后续取链必败（ABF-240 类首点根因之一）。
            pc, _err_s = self._115_pick_from_search(name)
            if pc:
                try:
                    sf = _to_text(self._115_search_fid.get(pc))
                    if info_hash and sf and \
                            not (self._115_last_fid.get(info_hash)
                                 or self._115_disk_get_fid(info_hash)):
                        self._115_last_fid[info_hash] = sf
                        self._115_disk_put(info_hash, fid=sf, name=name)
                except Exception:
                    pass
                return pc, ""
            return "", "网盘中未找到视频文件"
        return "", "任务未返回文件信息"

    @staticmethod
    def _115_safe_name(name):
        n = re.sub(r"\s+", " ", _to_text(name))
        n = re.sub(r'[\\/:*?"<>|\r\n\t]', "", n)
        return n.strip()[:120].strip(" .")

    @classmethod
    def _115_new_name(cls, title, orig, label="", number=""):
        """对齐 javdbui._offline_new_name：title_label + 番号前置。"""
        title = cls._115_safe_name(title)
        orig = cls._115_safe_name(orig)
        label = cls._115_safe_name(label)
        number = cls._115_safe_name(number)
        if not title:
            name = orig
        elif label:
            ext = os.path.splitext(orig)[1]
            tail = label if (not ext or label.lower().endswith(ext.lower())) \
                else label + ext
            if tail == title:
                name = orig
            else:
                name = "%s_%s" % (title, tail)
                if len(name) > 140:
                    room = max(8, 140 - len(tail) - 1)
                    name = "%s_%s" % (title[:room], tail)
                if name == orig:
                    name = orig
        elif orig == title or orig.startswith(title + "_"):
            name = orig
        elif number and _to_text(orig).startswith(number):
            # 盘上已按「番号_…」命名，禁止再拼 title 造成双前缀
            name = orig
        else:
            name = "%s_%s" % (title, orig)
        # 番号前置（ABF-390_xxx）；已带该番号则不重复加
        if number and name and not name.startswith(number):
            name = "%s_%s" % (number, name)
        return name

    def _115_rename(self, fid, new_name):
        if not fid or not new_name:
            return False
        try:
            self._115_require()
            r = self.session.post(
                "https://webapi.115.com/files/edit",
                data={"fid": fid, "file_name": new_name},
                headers=self._115_headers({
                    "Referer": "https://115.com/",
                    "Origin": "https://115.com",
                    "Content-Type":
                        "application/x-www-form-urlencoded; charset=UTF-8",
                }),
                timeout=15)
            d = _115_json(r.text, {})
            return bool(d.get("state"))
        except Exception:
            return False

    def _115_move(self, pid, fid):
        """把 fid 移动到 pid 目录（对齐 javdbui._offline_move /files/move）。"""
        if not fid or not pid:
            return False
        try:
            self._115_require()
            r = self.session.post(
                "https://webapi.115.com/files/move",
                data={"pid": pid, "fid[0]": fid},
                headers=self._115_headers({
                    "Referer": "https://115.com/",
                    "Origin": "https://115.com",
                }),
                timeout=15)
            d = _115_json(r.text, {})
            return bool(d.get("state"))
        except Exception:
            return False

    def _115_find_file_loc(self, pickcode):
        """定位 pickcode 文件当前位置（全局：离线根 + 根目录 + 一层子目录）。
        返回 (fid, name, parent_cid, offline_root_cid)：
        parent_cid=文件所在文件夹；offline_root_cid=云下载等离线根。
        已在根目录时 parent_cid==offline_root_cid；找不到返回 ("","","","")。"""
        pc = _to_text(pickcode)
        if not pc:
            return "", "", "", ""
        try:
            roots = list(self._115_offline_cids())
            # 根目录也要搜：save_path=0 / look 等非离线根下的任务夹
            if "0" not in roots:
                roots.append("0")
            for root_cid in roots:
                items = [x for x in self._115_list_dir(root_cid)
                         if isinstance(x, dict)]
                for it in items:
                    if _to_text(it.get("pc")) == pc:
                        fid = _to_text(it.get("fid") or it.get("cid"))
                        name = _to_text(it.get("n") or it.get("name"))
                        if fid:
                            return fid, name, root_cid, root_cid
                for it in items:
                    if _safe_int(it.get("fc"), -1) != 0:
                        continue
                    folder_fid = _to_text(it.get("fid") or it.get("cid"))
                    if not folder_fid:
                        continue
                    for sub in self._115_list_dir(folder_fid):
                        if not isinstance(sub, dict):
                            continue
                        if _to_text(sub.get("pc")) == pc:
                            fid = _to_text(sub.get("fid") or sub.get("cid"))
                            name = _to_text(sub.get("n") or sub.get("name"))
                            if fid:
                                return fid, name, folder_fid, root_cid
                        # 再深一层：look/noname/xxx 这类嵌套任务夹
                        if _safe_int(sub.get("fc"), -1) != 0:
                            continue
                        sub_fid = _to_text(sub.get("fid") or sub.get("cid"))
                        if not sub_fid:
                            continue
                        for deep in self._115_list_dir(sub_fid):
                            if not isinstance(deep, dict):
                                continue
                            if _to_text(deep.get("pc")) == pc:
                                fid = _to_text(
                                    deep.get("fid") or deep.get("cid"))
                                name = _to_text(
                                    deep.get("n") or deep.get("name"))
                                if fid:
                                    return fid, name, sub_fid, root_cid
        except Exception:
            pass
        # 兜底：搜盘按 pickcode（全局，不依赖目录遍历）
        try:
            data = self._115_search("", page=1)
            # search 接口不带 pick_code 时用 name 搜不到；改走 fid 反查
        except Exception:
            pass
        try:
            fid, name = self._115_fid_of_pc(pc)
            if fid:
                return fid, name, "", self._115_cloud_root()
        except Exception:
            pass
        return "", "", "", ""

    def _115_tidy_pc(self, pickcode, title="", label="", number=""):
        """拿到 pickcode 后按 javdbui 规则重命名（番号前置），
        并把文件从 BT 任务文件夹移到云下载根目录（对齐 _pull_out_of_task_folder）。
        失败不影响播放。无论 find/ren 是否成功，最后都强制按番号 sweep。"""
        if not (number or title):
            return
        try:
            if pickcode:
                fid, orig, parent_cid, root_cid = self._115_find_file_loc(
                    pickcode)
                if not fid:
                    fid = _to_text(self._115_search_fid.get(pickcode) or "")
                    if not fid:
                        fid, orig = self._115_fid_of_pc(pickcode)
                if fid and not orig:
                    for cid in self._115_offline_cids():
                        for it in self._115_list_dir(cid):
                            if not isinstance(it, dict):
                                continue
                            if _to_text(it.get("pc")) == pickcode:
                                orig = _to_text(
                                    it.get("n") or it.get("name"))
                                fid = _to_text(
                                    it.get("fid") or it.get("cid"))
                                parent_cid = root_cid = cid
                                break
                        if orig:
                            break
                if fid and orig:
                    new = self._115_new_name(title, orig, label, number)
                    if new and new != orig:
                        self._115_rename(fid, new)
                    # 移出 BT 任务文件夹 → 云下载根，使命名单独可见
                    # 目标恒为云下载根（不是 find 返回的任意 root）
                    cloud = self._115_cloud_root()
                    if parent_cid and parent_cid != cloud:
                        if self._115_move(cloud, fid):
                            try:
                                kids = [
                                    x for x in self._115_list_dir(parent_cid)
                                    if isinstance(x, dict)]
                                if not kids:
                                    self._delete_115_file(parent_cid)
                            except Exception:
                                pass
        except Exception:
            pass
        # 按番号清扫：find/fid 失败也要搬；任务列表清空后 monitor 不会再补
        try:
            self._115_tidy_sweep(number or title, "")
        except Exception:
            pass

    def _115_tidy_sweep(self, key, cloud=""):
        """把 key（番号/标题）命中的、仍不在云下载根的视频文件移过去。"""
        key = _to_text(key or "").strip()
        if not key:
            return
        cloud = _to_text(cloud or "") or self._115_cloud_root()
        if not cloud:
            return
        key_low = key.lower()
        # 番号形态用「前缀匹配」，避免 ABF-376 误伤 ABF-3760
        is_code = bool(re.match(
            r"^[A-Za-z]{2,12}[-_]?\d{2,8}$", key))

        def _match(name):
            n = _to_text(name or "")
            if not n:
                return False
            nl = n.lower()
            if is_code:
                return bool(re.match(
                    r"^%s(?:[-_\s]|$)" % re.escape(key_low), nl)) \
                    or key_low in nl
            return key_low in nl

        seen = set()

        def _walk(cid, depth):
            if depth > 4 or not cid or cid in seen:
                return
            seen.add(cid)
            try:
                items = self._115_list_dir(cid)
            except Exception:
                return
            if not isinstance(items, list):
                return
            for it in items:
                if not isinstance(it, dict):
                    continue
                try:
                    fc = _safe_int(it.get("fc"), -1)
                    fid = _to_text(it.get("fid") or it.get("cid") or "")
                    name = _to_text(it.get("n") or it.get("name") or "")
                    if fc == 0:
                        # 任务夹/子目录继续下钻（look/noname 这类）
                        # 云下载本身不再下钻（目标目录）
                        if fid == cloud:
                            continue
                        if name and name not in (
                                "云下载", "最近接收", "alist-tvbox-offline",
                                "alist-tvbox-temp"):
                            _walk(fid, depth + 1)
                        continue
                    if fc != 1 or not fid or not _match(name):
                        continue
                    if not self.isVideoFormat(name):
                        continue
                    if not self._115_move(cloud, fid):
                        continue
                    # 源目录空了则删掉任务夹
                    try:
                        kids = [x for x in self._115_list_dir(cid)
                                if isinstance(x, dict)]
                        if not kids and cid != cloud:
                            self._delete_115_file(cid)
                    except Exception:
                        pass
                except Exception:
                    continue

        # ① 搜盘：全局按 key 找视频 fid（不依赖目录树，最稳）
        try:
            data = self._115_search(key)
            for it in (data.get("list") or []):
                if not isinstance(it, dict):
                    continue
                if _safe_int(it.get("fc"), 0) != 1:
                    continue
                name = _to_text(it.get("n") or it.get("name") or "")
                fid = _to_text(it.get("fid") or it.get("cid") or "")
                if not fid or not _match(name):
                    continue
                if not self.isVideoFormat(name):
                    continue
                try:
                    self._115_move(cloud, fid)
                except Exception:
                    pass
        except Exception:
            pass
        # ② 根目录 "0" 下钻：noname/look 等直接挂在根下的任务夹
        #    （不在 _115_offline_cids() 里，只走离线根会漏）
        _walk("0", 0)
        # ③ 离线根本身
        for root in self._115_offline_cids():
            if root and root != cloud:
                _walk(root, 0)

    def _submit_offline_115(self, magnet, title="", label="", number=""):
        title = _to_text(title)
        label = _to_text(label)
        number = _to_text(number)
        if not self.cookie:
            return {"parse": 0, "jx": 0, "url": "", "header": {},
                    "msg": "未配置115 Cookie，无法提交离线"}
        info_hash = self._115_magnet_hash(magnet)
        if not info_hash:
            return {"parse": 0, "jx": 0, "url": "", "header": {},
                    "msg": "无法从磁力中解析 info_hash"}

        if self.enable_offline_monitor:
            self._115_start_monitor()

        cached_pc = self._cache_115_file.get(info_hash)
        if cached_pc:
            res = self._115_play_pickcode(cached_pc, info_hash)
            if res.get("url"):
                self._115_tidy_pc(cached_pc, title, label, number)
                return res
            self._cache_115_file.pop(info_hash, None)

        hit_url = self._115_disk_get_url(info_hash)
        if hit_url:
            pc0 = self._115_disk_get_pc(info_hash)
            self._note_115_played(info_hash, pc0)
            if pc0:
                self._115_tidy_pc(pc0, title, label, number)
            return self._115_result(hit_url.get("url") or "",
                                    hit_url.get("ck") or "")
        disk_pc = self._115_disk_get_pc(info_hash)
        if disk_pc:
            res = self._115_play_pickcode(disk_pc, info_hash)
            if res.get("url"):
                self._115_tidy_pc(disk_pc, title, label, number)
                return res
            self._115_disk_drop_pc(info_hash)

        # 对齐 javdbui：有 title/label/number 时先搜网盘（不看离线任务状态）；
        # 无 meta（115off/裸磁力）时用 last_name 兜底，避免跳过搜盘直接走任务/redo
        last_kw = _to_text(self._115_last_name.get(info_hash) or "")
        if title or label or number or last_kw:
            try:
                hints = []
                for kw in (number, title, label, last_kw,
                           self._115_magnet_name(magnet)):
                    kw = _to_text(kw)
                    if kw and kw not in hints:
                        hints.append(kw)
                for kw in hints:
                    pc_s, err_s = self._115_pick_from_search(kw)
                    if not pc_s:
                        continue
                    self._115_tidy_pc(pc_s, title, label, number)
                    res = self._115_play_pickcode(pc_s, info_hash)
                    if not res.get("url"):
                        # 搜到文件但取链瞬败：同点击短重试，避免首点白搜
                        for _ in range(2):
                            time.sleep(1)
                            res = self._115_play_pickcode(pc_s, info_hash)
                            if res.get("url"):
                                break
                    if res.get("url"):
                        # 成功才写缓存：失败不污染 _cache_115_file/task，
                        # 并继续试下一个关键词（原 break 导致首点失败）
                        sf = _to_text(self._115_search_fid.get(pc_s) or "")
                        if sf:
                            self._115_last_fid[info_hash] = sf
                            self._115_disk_put(info_hash, fid=sf, name=kw)
                        self._115_last_name[info_hash] = kw
                        self._cache_115_file[info_hash] = pc_s
                        self._cache_115_task[info_hash] = {
                            "ts": time.time(), "state": "done"}
                        return res
                    # 取链持续失败：记下 last_name，后续任务/磁盘兜底仍可用
                    self._115_last_name[info_hash] = kw
            except Exception:
                pass

        t = self._cache_115_task.get(info_hash)
        if isinstance(t, dict) and t.get("state") == "failed" \
                and time.time() - t.get("ts", 0) < PAN115_FAILED_TTL:
            return {"parse": 0, "jx": 0, "url": "", "header": {},
                    "msg": "115离线任务失败: %s"
                           % (t.get("msg") or "离线下载失败")}

        task, done, failed, pct, msg, pc = self._115_quick_probe(info_hash)
        if failed:
            self._cache_115_task[info_hash] = {"ts": time.time(),
                                               "state": "failed",
                                               "msg": msg}
            return {"parse": 0, "jx": 0, "url": "", "header": {},
                    "msg": "115离线任务失败: %s" % msg}
        if task and not failed:
            pick_code, err = self._115_resolve_task_file(task)
            if not pick_code and done:
                # 任务已完成但文件未入库：短等重试 resolve/搜盘，
                # 避免误 redo 删任务导致首点失败
                for _ in range(3):
                    time.sleep(1)
                    pick_code, err = self._115_resolve_task_file(task)
                    if pick_code:
                        break
                    alt0 = self._115_recover_playable(
                        info_hash, magnet, title, label, number)
                    if alt0:
                        return alt0
            if pick_code:
                res = self._115_play_or_reoffline(
                    pick_code, info_hash, magnet, title, label, number)
                if res.get("url"):
                    # 成功才写缓存：避免坏 pc 污染首点（ABF-240 类）
                    self._cache_115_file[info_hash] = pick_code
                    self._cache_115_task[info_hash] = {
                        "ts": time.time(), "state": "done"}
                    self._115_offline_ok[info_hash] = True
                    return res
                # 取链仍失败：不直接首点判死，继续走等待/提交兜底
                if not done:
                    pass
                else:
                    return res
            if done:
                # 磁盘可能仍有可播文件，先兜底搜盘，避免误删任务重提
                alt = self._115_recover_playable(
                    info_hash, magnet, title, label, number)
                if alt:
                    return alt
                return self._115_redo_offline(info_hash, magnet,
                                              title, label, number)
        if not task:
            disk_name = (self._115_last_name.get(info_hash)
                         or self._115_magnet_name(magnet))
            if disk_name:
                try:
                    for cid in self._115_offline_cids():
                        for pc, dfid, dn in self._115_find_video_on_disk(
                                disk_name, cid):
                            self._115_last_fid[info_hash] = dfid
                            self._115_last_name[info_hash] = disk_name
                            res = self._115_play_pickcode(pc, info_hash)
                            if res.get("url"):
                                self._cache_115_file[info_hash] = pc
                                self._cache_115_task[info_hash] = {
                                    "ts": time.time(), "state": "done"}
                                return res
                except Exception:
                    pass
        if task and not done:
            self._cache_115_task[info_hash] = {"ts": time.time(),
                                               "state": "downloading",
                                               "pct": pct, "msg": msg}
            if self.pan115_play_wait > 0:
                return self._115_wait_play_or_recover(
                    info_hash, magnet, title, label, number)
            # 不等待时：超时前文件可能已在盘上，仍搜一次
            alt = self._115_recover_playable(
                info_hash, magnet, title, label, number)
            if alt:
                return alt
            return {"parse": 0, "jx": 0, "url": "", "header": {},
                    "msg": "请再次点击进入播放"}

        now = time.time()
        if now - self._115_last_submit.get(info_hash, 0) < \
                PAN115_SUBMIT_COOLDOWN:
            # 冷却内：可能 prewarm 刚提交，等待完成并搜盘兜底
            return self._115_wait_play_or_recover(
                info_hash, magnet, title, label, number)

        with self._offline_lock:
            inflight = info_hash in self._offline_pending
            if not inflight:
                self._offline_pending.add(info_hash)
        if inflight:
            task = self._115_find_task_safe(info_hash)
            if task:
                done, failed, pct, msg, pc = self._115_task_detail(task)
                if failed:
                    return {"parse": 0, "jx": 0, "url": "", "header": {},
                            "msg": "115离线任务失败: %s" % msg}
                if done:
                    pick_code, err = self._115_resolve_task_file(task)
                    if pick_code:
                        self._cache_115_file[info_hash] = pick_code
                        res = self._115_play_or_reoffline(
                            pick_code, info_hash, magnet, title, label, number)
                        if res.get("url"):
                            self._115_offline_ok[info_hash] = True
                            return res
            # prewarm 占用中：等待其提交完成并取链/搜盘
            return self._115_wait_play_or_recover(
                info_hash, magnet, title, label, number)

        try:
            ok, err = self._115_offline_add(magnet)
            self._115_last_submit[info_hash] = now
        except Exception as e:
            self._115_invalidate_task_list()
            with self._offline_lock:
                self._offline_pending.discard(info_hash)
            return {"parse": 0, "jx": 0, "url": "", "header": {},
                    "msg": "提交115离线失败：%s" % e}

        self._115_invalidate_task_list()

        if not ok:
            task = self._115_find_task_safe(info_hash)
            if task:
                done, failed, pct, msg, pc = self._115_task_detail(task)
                if failed:
                    with self._offline_lock:
                        self._offline_pending.discard(info_hash)
                    return {"parse": 0, "jx": 0, "url": "", "header": {},
                            "msg": "115离线任务失败: %s" % msg}
                if done:
                    pick_code, err2 = self._115_resolve_task_file(task)
                    if pick_code:
                        self._cache_115_file[info_hash] = pick_code
                        with self._offline_lock:
                            self._offline_pending.discard(info_hash)
                        res = self._115_play_or_reoffline(
                            pick_code, info_hash, magnet, title, label, number)
                        if res.get("url"):
                            self._115_offline_ok[info_hash] = True
                        return res
                with self._offline_lock:
                    self._offline_pending.discard(info_hash)
                return self._115_wait_play_or_recover(
                    info_hash, magnet, title, label, number, timeout=0)
            with self._offline_lock:
                self._offline_pending.discard(info_hash)
            return {"parse": 0, "jx": 0, "url": "", "header": {},
                    "msg": "115离线提交失败：%s" % (err or "未知错误")}

        self._cache_115_task[info_hash] = {"ts": now, "state": "submitted"}

        try:
            if self.pan115_play_wait > 0:
                return self._115_wait_play_or_recover(
                    info_hash, magnet, title, label, number)
            # 不等待：提交后仍搜一次盘（可能秒完成）
            alt = self._115_recover_playable(
                info_hash, magnet, title, label, number)
            if alt:
                return alt
            return {"parse": 0, "jx": 0, "url": "", "header": {},
                    "msg": "请再次点击进入播放"}
        finally:
            with self._offline_lock:
                self._offline_pending.discard(info_hash)

    def _115_wait_done_task(self, info_hash, timeout=None):
        budget = self.pan115_timeout if timeout is None \
            else max(0, int(timeout))
        deadline = time.time() + budget
        last = "0%"
        self._115_active_wait += 1
        try:
            i = 0
            while True:
                i += 1

                task = self._115_find_task_safe(
                    info_hash, ttl=PAN115_TASK_LIST_POLL_TTL,
                    first_only=(i % 4 != 0))
                done, failed, pct, msg, pc = self._115_task_detail(task)
                if done and task:
                    return task, ""
                if failed:
                    return None, msg
                last = "%d%%" % pct
                if time.time() >= deadline:
                    # 超时前全量再找一次：first_only 可能漏掉非首页任务
                    try:
                        task = self._115_find_task_safe(
                            info_hash, ttl=0, first_only=False)
                        done, failed, pct, msg, pc = \
                            self._115_task_detail(task)
                        if done and task:
                            return task, ""
                        if failed:
                            return None, msg
                        last = "%d%%" % pct
                    except Exception:
                        pass
                    return None, last
                time.sleep(PAN115_POLL_FAST if i <= 8
                           else PAN115_POLL_INTERVAL)
        finally:
            self._115_active_wait = max(0, self._115_active_wait - 1)

    def _115_start_monitor(self):
        if not self.enable_offline_monitor:
            return
        with self._115_monitor_lock:
            th = self._115_monitor_thread
            if th is not None and th.is_alive():
                return
            self._115_monitor_stop = False
            th = threading.Thread(target=self._115_monitor_loop,
                                  name="115-offline-monitor", daemon=True)
            self._115_monitor_thread = th
            th.start()

    def _115_monitor_loop(self):
        while not self._115_monitor_stop:
            try:
                self._115_monitor_tick()
            except Exception:
                pass
            time.sleep(self._115_monitor_interval())

    def _115_monitor_interval(self):

        if self._115_active_wait > 0:
            return PAN115_MONITOR_IDLE
        now = time.time()
        for t in self._cache_115_task.values():
            if not isinstance(t, dict):
                continue
            if t.get("state") not in ("submitted", "downloading",
                                      "resolving"):
                continue
            if now - t.get("ts", 0) < 60:
                return PAN115_MONITOR_BUSY
        return PAN115_MONITOR_IDLE

    def _115_monitor_tick(self):
        now = time.time()
        targets = []
        for h, t in list(self._cache_115_task.items()):
            if not isinstance(t, dict):
                continue
            st = t.get("state")
            if st not in ("submitted", "downloading", "resolving"):
                continue
            if now - t.get("ts", 0) > PAN115_MONITOR_MAX_AGE:
                self._cache_115_task.pop(h, None)
                continue
            targets.append((h, t))
        for h, t in targets:
            try:
                self._115_monitor_one(h, t, now)
            except Exception:
                continue

    def _115_monitor_one(self, h, t, now):
        try:
            task = self._115_find_task(h)
        except Exception:
            return
        age = now - t.get("ts", now)
        if not task:
            if age < PAN115_TASK_WAIT_MAX:
                return
            self._cache_115_task[h] = {"ts": now, "state": "missing",
                                       "msg": "任务未找到"}
            return
        done, failed, pct, msg, pc = self._115_task_detail(task)
        if failed:
            self._cache_115_task[h] = {"ts": now, "state": "failed",
                                       "msg": msg}
            return
        if done:
            pick_code, err = self._115_resolve_task_file(task)
            if pick_code:
                self._cache_115_file[h] = pick_code
                self._cache_115_task[h] = {"ts": now, "state": "done",
                                           "pct": 100, "msg": "完成"}
                # 离线完成即记成功：详情首开（播放前）简介就能显示，
                # 不必等第二次点开或先播一次。
                self._115_offline_ok[h] = True
                # 无条件落盘 pc+ok：取链失败/任务列表清空/重启后，
                # 详情首开仍能识别「115已离线成功」（不依赖 play_pickcode 成功）
                try:
                    self._115_disk_put(h, pc=pick_code, ok=True)
                except Exception:
                    pass
                # 命名并移出 BT 任务夹 → 云下载根，使命名单独可见
                # （原先只有播放路径才 tidy，后台下完会一直留在任务文件夹）
                try:
                    tname = _to_text(task.get("name") or "")
                    tnum = ""
                    nm_t = re.match(
                        r'^\[?([A-Za-z][A-Za-z0-9]{1,15}[-_ ]?\d{2,8})\]?',
                        tname)
                    if nm_t:
                        tnum = nm_t.group(1).replace("_", "-")
                    if tname or tnum:
                        self._115_tidy_async(pick_code, tname, "", tnum)
                except Exception:
                    pass
                try:
                    # 后台监控/预热下载完成只预热直链，不参与"删上一部"：
                    # 否则下一集在后台下完，正在看的那集就被删了。
                    self._115_play_pickcode(pick_code, h, remember=False)
                except Exception:
                    pass
            elif age < PAN115_RESOLVE_MAX_AGE:
                self._cache_115_task[h] = {"ts": t.get("ts", now),
                                           "state": "resolving",
                                           "pct": 100,
                                           "msg": "等待文件入库"}
            else:
                self._cache_115_task[h] = {"ts": now, "state": "failed",
                                           "msg": "离线完成但未找到文件"}
            return
        self._cache_115_task[h] = {"ts": t.get("ts", now),
                                   "state": "downloading",
                                   "pct": pct, "msg": msg}

    def _115_prewarm(self, magnet):
        try:
            if not self.enable_offline_115:
                return
            if not self.cookie:
                return
            h = self._115_magnet_hash(magnet)
            if not h:
                return
            if (self._cache_115_url.get(h) or self._cache_115_file.get(h)
                    or self._115_disk_get_pc(h)
                    or self._115_disk_get_url(h)):
                return
            t = self._cache_115_task.get(h)
            if isinstance(t, dict) and t.get("state") in (
                    "submitted", "downloading", "resolving", "done",
                    "failed"):
                return
            with self._offline_lock:
                if h in self._offline_pending:
                    return
                self._offline_pending.add(h)
            try:
                ok, _err = self._115_offline_add(magnet)
                self._115_last_submit[h] = time.time()
                self._115_invalidate_task_list()
                if ok:
                    self._cache_115_task[h] = {"ts": time.time(),
                                               "state": "submitted"}
            finally:
                with self._offline_lock:
                    self._offline_pending.discard(h)
        except Exception:
            pass

LIST_CACHE_TTL = 600
_api_cache = {}
_api_cache_max = 200

BATCH_PAGES = 8
BATCH_SIZE = min(PER_PAGE * BATCH_PAGES, 100)
PAGES_AHEAD = 8
PREFETCH_BATCHES = 4
WARMUP_BATCHES = 4
DISK_CACHE_DIR = os.path.join("/tmp", "niuc_wp_cache")
DISK_CACHE_TTL = 3600
_inflight_lock = threading.Lock()
_inflight = {}

MAGNET_RE = re.compile(r"magnet:\?xt=urn:btih:[A-Za-z0-9]+(?:&[^\s\"'<>）)】]*)?")

TAG_RE = re.compile(r"<[^>]+>")

def _headers():
    return {
        "User-Agent": UA,
        "Accept": "application/json, text/html;q=0.9,*/*;q=0.8",
        "Referer": HOST + "/",
    }

_http_session = None

_NET_PROXY = ""
_NET_PROXIES = {}
_PROXY_MEDIA = False
_ALL_SESSIONS = weakref.WeakSet()

def _normalize_proxy_url(value):
    if value is None:
        return ""
    if isinstance(value, dict):
        value = (value.get("https") or value.get("http")
            or value.get("all") or value.get("proxy") or "")
    value = _to_text(value).strip()
    if not value:
        return ""
    low = value.lower()
    if not (low.startswith("http://") or low.startswith("https://")
            or low.startswith("socks4://") or low.startswith("socks5://")
            or low.startswith("socks://")):
        value = "http://" + value
    return value

def _proxy_dict(url):
    if not url:
        return {}
    return {"http": url, "https": url}

def _apply_proxy_to_session(sess, enabled=True):
    if sess is None:
        return sess
    try:
        if not enabled:
            sess.proxies = {}
            sess.trust_env = True
            _ALL_SESSIONS.discard(sess)
            return sess
        if _NET_PROXIES:
            sess.proxies = dict(_NET_PROXIES)
            sess.trust_env = False
        else:
            sess.proxies = {}
            sess.trust_env = True
        _ALL_SESSIONS.add(sess)
    except Exception:
        pass
    return sess

def _apply_net_proxy(value, media=False):
    global _NET_PROXY, _NET_PROXIES, _PROXY_MEDIA, _http_session
    _NET_PROXY = _normalize_proxy_url(value)
    _NET_PROXIES = _proxy_dict(_NET_PROXY)
    _PROXY_MEDIA = bool(media)
    for _s in list(_ALL_SESSIONS):
        _apply_proxy_to_session(_s)
    _apply_proxy_to_session(_http_session)
    return _NET_PROXY

def _urllib_opener():
    if not _NET_PROXY or _NET_PROXY.lower().startswith("socks"):
        return None
    try:
        ph = urllib.request.ProxyHandler(
            {"http": _NET_PROXY, "https": _NET_PROXY})
        return urllib.request.build_opener(ph)
    except Exception:
        return None

def _get_session():
    global _http_session
    if requests is None:
        return None
    if _http_session is None:
        try:
            _http_session = requests.Session()
            _http_session.headers.update(_headers())
        except Exception:
            pass
    if _http_session is not None:
        _apply_proxy_to_session(_http_session)
    return _http_session

def http_get(url, timeout=20, retry=2):
    last = None
    for i in range(retry + 1):
        try:
            sess = _get_session()
            if sess is not None:
                r = sess.get(url, timeout=timeout)
                r.encoding = "utf-8"
                return r.text
            req = urllib.request.Request(url, headers=_headers())
            opener = _urllib_opener()
            if opener is not None:
                with opener.open(req, timeout=timeout) as r:
                    return r.read().decode("utf-8", "ignore")
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", "ignore")
        except Exception as e:
            last = e
            if i < retry:
                time.sleep(0.8 * (i + 1))
    raise RuntimeError("请求失败: %s (%s)" % (url, last))

def _disk_cache_path(url):
    try:
        key = hashlib.md5(url.encode("utf-8")).hexdigest()
        return os.path.join(DISK_CACHE_DIR, key + ".json")
    except Exception:
        return None

def _disk_cache_get(url, ttl):
    path = _disk_cache_path(url)
    if not path:
        return None
    try:
        if time.time() - os.path.getmtime(path) > ttl:
            try:
                os.remove(path)
            except OSError:
                pass
            return None
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None

def _disk_cache_put(url, data):
    path = _disk_cache_path(url)
    if not path:
        return
    try:
        if not os.path.isdir(DISK_CACHE_DIR):
            os.makedirs(DISK_CACHE_DIR, exist_ok=True)
        tmp = path + ".%d.tmp" % os.getpid()
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(tmp, path)
    except Exception:
        try:
            os.remove(path + ".%d.tmp" % os.getpid())
        except OSError:
            pass

def _api_fetch(url):
    data = json.loads(http_get(url, timeout=20, retry=1))
    if len(_api_cache) >= _api_cache_max:
        _api_cache.clear()
    _api_cache[url] = (time.time(), data)
    _disk_cache_put(url, data)
    return data

def api(path, **params):
    q = urllib.parse.urlencode(params, doseq=True)
    url = "%s/%s?%s" % (API, path.lstrip("/"), q)
    now = time.time()
    hit = _api_cache.get(url)
    if hit and now - hit[0] < LIST_CACHE_TTL:
        return hit[1]
    hit = _disk_cache_get(url, DISK_CACHE_TTL)
    if hit is not None:
        _api_cache[url] = (now, hit)
        return hit

    with _inflight_lock:
        ev = _inflight.get(url)
        if ev is not None:
            waiter = ev
        else:
            waiter = None
            ev = threading.Event()
            _inflight[url] = ev
    if waiter is not None:
        waiter.wait(30)
        hit = _api_cache.get(url)
        if hit:
            return hit[1]
        return _api_fetch(url)
    try:
        return _api_fetch(url)
    finally:
        with _inflight_lock:
            _inflight.pop(url, None)
            ev.set()

def _posts(params):
    params.setdefault("per_page", PER_PAGE)
    params.setdefault("_fields", "id,title,content,date")
    return api("posts", **params)

def fix_url(url, host=HOST):
    if not url:
        return ""
    if url.startswith("//"):
        return "https:" + url
    if url.startswith("http://") or url.startswith("https://") or url.startswith("magnet:"):
        return url
    return urllib.parse.urljoin(host.rstrip("/") + "/", url)

def _pic_with_headers(url):
    if not url or "@Referer=" in url or "@User-Agent=" in url:
        return url
    try:
        ref = urllib.parse.quote(HOST + "/", safe=":/")
        ua = urllib.parse.quote(UA, safe="")
        return "%s@Referer=%s@User-Agent=%s" % (url, ref, ua)
    except Exception:
        return url

def _proxy_pic(url):
    if not url:
        return PIC_PROXY.get("fallback") or ""
    mode = PIC_PROXY.get("mode", "origin")
    if mode == "origin":
        return _pic_with_headers(fix_url(url))
    if mode == "local":
        port = PIC_PROXY.get("port", 9978)
        return "http://127.0.0.1:%s/proxy?url=%s" % (
            port, urllib.parse.quote(url, safe=""))
    try:
        mirrors = PIC_PROXY.get("mirrors") or ("https://wsrv.nl/",)
        idx = int(hashlib.md5(url.encode("utf-8")).hexdigest(), 16) % len(mirrors)
        base = mirrors[idx].rstrip("/") + "/?url="
        target = base + urllib.parse.quote(url, safe="")
        fallback = PIC_PROXY.get("fallback") or ""
        if fallback:
            target += "&default=" + urllib.parse.quote(fallback, safe="")
        return _pic_with_headers(target)
    except Exception:
        return _pic_with_headers(fix_url(url))

def clean_text(html):
    if not html:
        return ""
    t = re.sub(r"<br\s*/?>", "\n", html, flags=re.I)
    t = re.sub(r"</p>", "\n", t, flags=re.I)
    t = TAG_RE.sub("", t)
    t = unescape(t)
    lines = [re.sub(r"[ \t\u3000]+", " ", ln).strip() for ln in t.splitlines()]
    return "\n".join([ln for ln in lines if ln])

_IMG_SRC_RES = (
    re.compile(r'<img[^>]+src=["\']([^"\']+)["\']', re.I),
    re.compile(r'<img[^>]+data-(?:original|src|lazy-src|lazyload)=["\']([^"\']+)["\']', re.I),
)

def pick_pic(post):
    emb = post.get("_embedded") or {}
    media = emb.get("wp:featuredmedia") or []
    if media and isinstance(media, list):
        m0 = media[0]
        if isinstance(m0, dict):
            src = m0.get("source_url") or ""
            if src and "code" not in m0 and not src.lower().startswith("data:"):
                return fix_url(src)
    body = (post.get("content") or {}).get("rendered", "") or ""
    for rx in _IMG_SRC_RES:
        for m in rx.finditer(body):
            src = fix_url(m.group(1))
            low = src.lower()
            if not src or low.startswith("data:") or "gravatar" in low:
                continue
            if low.endswith((".gif", ".svg", ".ico")):
                continue
            return src
    return ""

def pick_remarks(post):
    body = clean_text((post.get("content") or {}).get("rendered", ""))
    excerpt = clean_text((post.get("excerpt") or {}).get("rendered", ""))
    text = body + "\n" + excerpt
    m = re.search(r"【(?:影片容量|资源大小|资源容量|文件大小|资源体积)】\s*[：:]?\s*([^\s【】\n]+)", text)
    if m:
        return m.group(1).replace("[", "").replace("]", "")
    m = re.search(r"\[?\d+(?:\.\d+)?\s*[VvGgTt](?:\d+(?:\.\d+)?[GgMm])?\]?", text)
    if m:
        return m.group(0).strip("[]")
    day = (post.get("date") or "")[:10]
    return day or "磁力"

def pick_magnets(text):
    out, seen = [], set()
    for m in MAGNET_RE.findall(text or ""):
        key = m.lower()
        if key not in seen:
            seen.add(key)
            out.append(m.rstrip("&"))
    return out

def _p115_magnet_label(idx, vod, magnet=""):
    """磁力条目显示名，对齐 javdbui._magnet_label：画质/字幕/大小，回退磁力N。
    NIUC 磁力为裸 btih（无 dn/size 元数据），从标题/简介/备注抽关键词。"""
    text = " ".join(x for x in (
        _to_text((vod or {}).get("vod_name") or ""),
        _to_text((vod or {}).get("vod_content") or ""),
        _to_text((vod or {}).get("vod_remarks") or ""),
        _to_text(magnet),
    ) if x)
    parts = []
    # 画质（javdbui 用 hd 标志；NIUC 从文案抽）
    if re.search(r"2160\s*p|4k|uhd", text, re.I):
        parts.append("4K")
    elif re.search(r"1080\s*p|full[\s-]?hd|\bhd\b|高清|蓝光|blu-?ray",
                   text, re.I):
        parts.append("高清")
    elif re.search(r"720\s*p", text, re.I):
        parts.append("720P")
    # 中字（javdbui cnsub）
    if re.search(r"中字|中文|字幕|c-?cn|chinese[\s-]?sub", text, re.I):
        parts.append("字幕")
    # 大小：标题常见【24V39.2G】，或 39.2G / 39.2GB 独立出现
    m = re.search(
        r"[【\[](?:\d+\s*[Vv]\s*)?(\d+(?:\.\d+)?)\s*([GgMm])(?:[Bb])?[】\]]",
        text)
    if not m:
        m = re.search(r"\b(\d+(?:\.\d+)?)\s*(GB|GiB|MB|MiB)\b", text, re.I)
    if not m:
        m = re.search(
            r"(\d+(?:\.\d+)?)\s*([GgMm])(?:[Bb])?(?![A-Za-z0-9])", text)
    if m:
        val = float(m.group(1))
        unit = m.group(2).upper().replace("IB", "B")
        if unit.startswith("G"):
            parts.append("%.2fGB" % val)
        else:
            parts.append("%.0fMB" % val)
    return " ".join(parts) or ("磁力%d" % (idx + 1))

def post_to_vod(post):
    title = clean_text((post.get("title") or {}).get("rendered", ""))
    return {
        "vod_id": str(post.get("id", "")),
        "vod_name": title,
        "vod_pic": _proxy_pic(pick_pic(post)),
        "vod_remarks": pick_remarks(post),
        "vod_time": (post.get("date") or "").replace("T", " "),
    }

def extract_vod_number(text):
    """从标题提取番号：开头 / 【】（） / 全文词边界，避免仅锚定开头漏提。"""
    text = _to_text(text or "")
    if not text:
        return ""
    m = re.match(r'^\[?([A-Za-z][A-Za-z0-9]{1,15}[-_ ]?\d{2,8})\]?', text)
    if m:
        return m.group(1).replace("_", "-")
    m = re.search(
        r'[【\[（(]\s*([A-Za-z][A-Za-z0-9]{1,15}[-_ ]?\d{2,8})\s*[】\]）)]',
        text)
    if m:
        return m.group(1).replace("_", "-")
    m = re.search(
        r'(?<![A-Za-z0-9])([A-Za-z]{2,15}[-_]?\d{2,8})(?![A-Za-z0-9])',
        text)
    if m:
        return m.group(1).replace("_", "-")
    return ""

def build_detail(post):
    body = (post.get("content") or {}).get("rendered", "")
    text = clean_text(body)
    vod = post_to_vod(post)
    title = _to_text(vod.get("vod_name") or "")
    date = (post.get("date") or "")
    vod["vod_year"] = date[:4]
    vod["vod_area"] = ""
    vod["vod_actor"] = ""
    vod["vod_director"] = ""
    vod["vod_lang"] = ""

    # 番号（对齐 javdbui info_lines 的番号行）
    # 允许字母数字混合前缀 + 更长数字：FC2PPV-5019245 等
    number = extract_vod_number(title)

    size = pick_remarks(post)
    # pick_remarks 无容量时回退日期/"磁力"，仅容量样式进 info_lines
    has_size = bool(re.search(r"\d\s*[VvGgTt]", size))
    mags = pick_magnets(body)

    # 结构化简介（对齐 javdbui：info_lines → vod_content / vod_desc）
    info_lines = []
    if number:
        info_lines.append("番号: %s" % number)
    if date:
        info_lines.append("发行: %s" % date[:10])
    if has_size:
        info_lines.append("大小: %s" % size)
    if mags:
        info_lines.append("磁力: %d条" % len(mags))
    if info_lines:
        vod["vod_content"] = "\n".join(info_lines)[:1200]
    else:
        vod["vod_content"] = text[:1200] or title
    vod["vod_desc"] = vod["vod_content"]

    # 一行摘要（OK影视标题下方简介多读 vod_blurb，对齐 javdbui）
    vod["vod_blurb"] = " | ".join([b for b in (
        number, date[:10],
        size if has_size else "",
        ("%d条磁力" % len(mags)) if mags else "",
    ) if b]) or title

    froms, urls = [], []
    if mags:
        items = ["磁力%d$%s" % (i + 1, m) for i, m in enumerate(mags)]
        froms.append("磁力")
        urls.append("#".join(items))

    vod["vod_play_from"] = "$$$".join(froms)
    vod["vod_play_url"] = "$$$".join(urls)
    vod["vod_play_note"] = "注意：磁力需要系统里有 BT 下载器（迅雷/qBittorrent 一类），App 本身不下 BT"
    return vod

_warmup_done = set()

def warmup_all():
    # 缓存过期后允许再次预热，避免长期运行(App不重启)时缓存失效后又变慢
    try:
        ts = getattr(warmup_all, "ts", 0)
        if time.time() - ts < max(60, LIST_CACHE_TTL - 60):
            return
        warmup_all.ts = time.time()
    except Exception:
        return

    def _job(tid, batches):
        # 每个分类内再并发拉取各批，缩短首批加载与翻页等待
        if ThreadPoolExecutor is None:
            for b in batches:
                try:
                    _fetch_batch(tid, b)
                except Exception:
                    pass
            return
        ex = ThreadPoolExecutor(max_workers=min(len(batches), 8))

        def _one(bb):
            try:
                _fetch_batch(tid, bb)
            except Exception:
                pass
        for b in batches:
            ex.submit(_one, b)
        threading.Thread(target=lambda: ex.shutdown(wait=True),
                         daemon=True).start()

    # 每分类预热前 WARMUP_BATCHES 批（覆盖前 WARMUP_BATCHES*BATCH_PAGES 页），
    # 让用户滑到底翻页时基本都命中缓存，不再现等网络。
    batches = list(range(max(1, WARMUP_BATCHES)))
    jobs = []
    jobs.append((CAT_ID, batches))
    for tid in TAG_IDS:
        jobs.append((tid, batches))
    for tid, bs in jobs:
        threading.Thread(target=_job, args=(tid, bs), daemon=True).start()

def home_list():
    out, seen = [], set()
    try:
        posts = _fetch_batch(CAT_ID, 0)[:PER_PAGE]
        _prefetch_next(CAT_ID, 1)
    except Exception:
        try:
            posts = _posts({"categories": CAT_ID, "page": 1, "per_page": PER_PAGE})
        except Exception:
            return out
    for p in posts:
        pid = p.get("id")
        if pid in seen:
            continue
        seen.add(pid)
        out.append(post_to_vod(p))
    return out

def _cat_params(tid, batch_idx, per_page):
    try:
        tid_int = int(tid)
    except (TypeError, ValueError):
        tid_int = CAT_ID
    if tid_int in TAG_IDS:
        params = {"categories": CAT_ID, "tags": tid_int}
    else:
        params = {"categories": tid_int}
    params["page"] = batch_idx + 1
    params["per_page"] = per_page
    return params

def _fetch_batch(tid, batch_idx):
    return _posts(_cat_params(tid, batch_idx, BATCH_SIZE))

def category_data(tid, page=1, extend=None, filter=None, prefetch=True):
    try:
        page = int(page)
    except (TypeError, ValueError):
        page = 1
    page = max(1, page)
    batch_idx, sub = divmod(page - 1, BATCH_PAGES)
    posts = _fetch_batch(tid, batch_idx)

    start = sub * PER_PAGE
    chunk = posts[start:start + PER_PAGE]
    if not chunk:
        # 切片为空：按当前页逐页取一次，避免空列表被 TVBox 当成"没有更多"
        try:
            chunk = _posts(_cat_params(tid, page - 1, PER_PAGE))
        except Exception:
            chunk = []

    lst, seen = [], set()
    for p in chunk:
        pid = p.get("id")
        if pid in seen:
            continue
        seen.add(pid)
        lst.append(post_to_vod(p))

    n = len(posts)
    # 始终留足后继页：pagecount 永远大于当前页，TVBox 不会提前判定到底
    pagecount = page + PAGES_AHEAD
    result = {
        "page": page,
        "pagecount": pagecount,
        "limit": PER_PAGE,
        # total 不能为 0，且与 pagecount*limit 保持一致
        "total": max(pagecount * PER_PAGE, len(lst) + 1),
        "list": lst,
    }
    if prefetch and n >= BATCH_SIZE:
        _prefetch_next(tid, batch_idx + 1)
    return result

def _prefetch_next(tid, next_batch_idx):
    try:
        pending = []
        for b in range(next_batch_idx, next_batch_idx + max(1, PREFETCH_BATCHES)):
            params = _cat_params(tid, b, BATCH_SIZE)
            q = urllib.parse.urlencode(params, doseq=True)
            url = "%s/posts?%s" % (API, q)
            if _disk_cache_get(url, DISK_CACHE_TTL) is None:
                pending.append(b)
        if not pending:
            return
        def _warm(b):
            try:
                _fetch_batch(tid, b)
            except Exception:
                pass
        if ThreadPoolExecutor is not None:
            workers = min(len(pending), 4)
            ex = ThreadPoolExecutor(max_workers=workers)
            for b in pending:
                ex.submit(_warm, b)
            threading.Thread(target=lambda: (ex.shutdown(wait=True)), daemon=True).start()
        else:
            for b in pending:
                threading.Thread(target=_warm, args=(b,), daemon=True).start()
    except Exception:
        pass

def detail_data(vid):
    vid = str(vid or "")
    m = re.search(r"(\d+)", vid)
    pid = m.group(1) if m else vid
    arr = []
    try:
        arr = _posts({"include": pid})
    except Exception:
        arr = []
    if not arr:
        pid2 = re.search(r"/(\d+)\.html", vid)
        if pid2:
            try:
                arr = _posts({"include": pid2.group(1)})
            except Exception:
                arr = []
    if not arr:
        return []
    return [build_detail(arr[0])]

def search_data(wd, page=1):
    posts = _posts({"search": wd, "page": page, "categories": CAT_IDS})
    lst, seen = [], set()
    for p in posts:
        pid = p.get("id")
        if pid in seen:
            continue
        seen.add(pid)
        lst.append(post_to_vod(p))
    return {
        "page": page,
        "pagecount": page + 1 if len(posts) >= PER_PAGE else page,
        "limit": PER_PAGE,
        "total": 0,
        "list": lst,
    }

def play_data(flag, url):
    url = fix_url(str(url or ""))
    header = {"User-Agent": UA, "Referer": HOST + "/"}
    if url.startswith("magnet:"):
        return {"parse": 0, "jx": 0, "playUrl": "", "url": url, "header": header}
    return {"parse": 1, "jx": 1, "playUrl": "", "url": url, "header": header}

def _normalize_extend(extend):
    if isinstance(extend, str) and extend.strip().startswith("{"):
        try:
            extend = json.loads(extend)
        except Exception:
            extend = {}
    if not isinstance(extend, dict):
        extend = {}
    return extend

def _normalize_param(param):
    if isinstance(param, str):
        try:
            param = json.loads(param)
        except Exception:
            param = {}
    if not isinstance(param, dict):
        param = {}
    return param

class Spider:
    def __init__(self):
        self.p115 = Pan115Spider()
        self.ua = UA
        self.timeout = 20
        self.site_referer = HOST + "/"
        self._entity_event = threading.Event()
        self._entity_stop = False
        self._home_videos_cache = None
        self._proxy_cache = {}
        self._proxy_cache_size = 0
        self.s = None
        self.session = None
        self.sess = None
        if requests is not None:
            try:
                self.s = requests.Session()
                self.session = self.s
                self.sess = self.s
            except Exception:
                pass

    def getDependence(self):
        return []

    def init(self, extend=""):
        global LIST_CACHE_TTL
        _ext_cfg = _normalize_extend(extend)
        _apply_net_proxy(_ext_cfg.get("proxy") or _ext_cfg.get("httpProxy")
            or _ext_cfg.get("proxyUrl") or _ext_cfg.get("proxyServer"),
            media=_ext_cfg.get("proxyMedia") or _ext_cfg.get("mediaProxy") or False)
        try:
            self.p115.init(extend)
        except Exception:
            pass
        ext = _ext_cfg
        mode = ext.get("pic_mode")
        if mode in ("wsrv", "origin", "local"):
            PIC_PROXY["mode"] = mode
        port = ext.get("pic_proxy_port") or ext.get("proxy_port")
        if port:
            try:
                PIC_PROXY["port"] = int(port)
            except (TypeError, ValueError):
                pass
        mirrors = ext.get("pic_mirrors")
        if isinstance(mirrors, str) and mirrors.strip():
            picked = tuple(m.strip() for m in mirrors.split(",") if m.strip())
            if picked:
                PIC_PROXY["mirrors"] = picked
        ttl = ext.get("list_cache_ttl")
        if ttl is not None:
            try:
                LIST_CACHE_TTL = max(0, min(86400, int(ttl)))
            except (TypeError, ValueError):
                pass
        dttl = ext.get("disk_cache_ttl")
        if dttl is not None:
            try:
                global DISK_CACHE_TTL
                DISK_CACHE_TTL = max(0, min(604800, int(dttl)))
            except (TypeError, ValueError):
                pass
        pf = ext.get("prefetch_batches")
        if pf is not None:
            try:
                global PREFETCH_BATCHES
                PREFETCH_BATCHES = max(0, min(8, int(pf)))
            except (TypeError, ValueError):
                pass
        for _sess in (self.s, self.session, self.sess):
            _apply_proxy_to_session(_sess)
        return None

    def homeContent(self, filter=None):
        classes = [{"type_id": str(c["type_id"]), "type_name": c["type_name"]}
            for c in CATE]
        try:
            threading.Thread(target=warmup_all, daemon=True).start()
        except Exception:
            pass
        return {"class": classes, "filters": {}}

    def homeVideoContent(self):
        # 首页推荐：接线 home_list()，此前硬编码空导致电视版首页空白
        if self._home_videos_cache:
            return {"list": self._home_videos_cache}
        try:
            lst = home_list()
        except Exception:
            lst = []
        if lst:
            self._home_videos_cache = lst
        return {"list": lst}

    def categoryContent(self, tid, pg=1, filter=None, extend=None):
        try:
            page = int(pg)
        except (TypeError, ValueError):
            page = 1
        try:
            return category_data(tid, page, extend, filter)
        except Exception:
            return {"page": page, "pagecount": page + PAGES_AHEAD,
                "limit": PER_PAGE,
                "total": (page + PAGES_AHEAD) * PER_PAGE, "list": []}

    def detailContent(self, ids):
        if isinstance(ids, (list, tuple)):
            vid = str(ids[0]) if ids else ""
        else:
            vid = str(ids or "")
        try:
            arr = detail_data(vid)
            if arr:
                self._attach_pans(arr[0])
                # 离线成功只写简介（vod_blurb/content），不进播放 msg。
                # 判定多通道（首开播放前就要显示）：
                # ① play_url 已挂 pan115f（_attach_pans 命中磁盘/任务 pc）
                # ② offline_ok（monitor 完成 / 任务 done / 播放成功时写入）
                # ③ 磁盘 file_cache/disk pc、任务 state=done 兜底
                #    （ttl 缓存过期或 offline_ok 尚未回写时仍能识别）
                p115 = getattr(self, "p115", None)
                if p115 is not None and getattr(
                        p115, "enable_offline_115", False):
                    play_url = _to_text(arr[0].get("vod_play_url") or "")
                    ok_map = getattr(p115, "_115_offline_ok", None) or {}
                    hit = "pan115f:" in play_url
                    if not hit:
                        for m in re.finditer(
                                r"btih:([A-Za-z0-9]+)", play_url, re.I):
                            hh = m.group(1).lower()
                            if hh in ok_map:
                                hit = True
                                break
                            try:
                                # 磁盘 ok 表（跨重启持久化）优先于内存
                                disk_ok = (
                                    p115._115_disk_data.get("ok") or {})
                                if hh in disk_ok:
                                    hit = True
                                    break
                                if (p115._cache_115_file.get(hh)
                                        or p115._115_disk_get_pc(hh)):
                                    hit = True
                                    break
                                ent = p115._cache_115_task.get(hh)
                                if (isinstance(ent, dict)
                                        and ent.get("state") == "done"):
                                    hit = True
                                    break
                            except Exception:
                                continue
                    # 搜盘兜底：任务列表已清空、内存/磁盘无 hash 时，
                    # 按番号在网盘找到已命名视频 → 离线成功（首开播放前）
                    if not hit:
                        try:
                            vod_name = _to_text(
                                arr[0].get("vod_name") or "")
                            kw = extract_vod_number(vod_name) or vod_name
                            if kw:
                                pc_s, _e2 = p115._115_pick_from_search(kw)
                                if pc_s:
                                    hit = True
                                    # 回填 hash→ok，下次不再搜盘
                                    for m3 in re.finditer(
                                            r"btih:([A-Za-z0-9]+)",
                                            play_url, re.I):
                                        try:
                                            p115._115_disk_put(
                                                m3.group(1).lower(),
                                                pc=pc_s, ok=True)
                                        except Exception:
                                            pass
                                    # 搜到已命名文件：首开即补 tidy，
                                    # 移出任务夹 → 云下载根单独可见
                                    # （任务列表已清空时 monitor/_115_eps
                                    #  都不会触发 tidy，只能在搜盘命中处补）
                                    try:
                                        p115._115_tidy_async(
                                            pc_s, vod_name, "", kw)
                                    except Exception:
                                        pass
                        except Exception:
                            pass
                    if hit:
                        succ = "115已离线成功"
                        # 成功句置顶：vod_content 常被 [:1200] 截断，
                        # 追加在尾部会被砍掉；remarks 是 OK影视标题下
                        # 小字实际展示字段，必须一并写入。
                        c2 = _to_text(arr[0].get("vod_content") or "")
                        if succ not in c2:
                            arr[0]["vod_content"] = (
                                (succ + "\n" + c2).strip()
                            )[:1200]
                            arr[0]["vod_desc"] = arr[0]["vod_content"]
                        b2 = _to_text(arr[0].get("vod_blurb") or "")
                        if succ not in b2:
                            arr[0]["vod_blurb"] = (
                                (succ + " | " + b2).strip()
                                if b2 else succ
                            )
                        r2 = _to_text(arr[0].get("vod_remarks") or "")
                        if succ not in r2:
                            arr[0]["vod_remarks"] = (
                                (succ + " | " + r2).strip()
                                if r2 else succ
                            )
            return {"list": arr}
        except Exception:
            return {"list": []}

    def _attach_pans(self, vod):
        play_url = vod.get("vod_play_url") or ""
        magnets = pick_magnets(play_url.replace("$$$", "\n"))
        if not magnets:
            return
        items = []
        seen = set()
        for mg in magnets:
            m = re.search(r"btih:([A-Za-z0-9]+)", mg, re.I)
            h = m.group(1) if m else ""
            if not h or h.lower() in seen:
                continue
            seen.add(h.lower())
            items.append({"label": _p115_magnet_label(len(items), vod, mg),
                "hash": h, "magnet": mg})
        if not items:
            return
        lines = []
        p115 = getattr(self, "p115", None)
        if (p115 is not None
                and getattr(p115, "enable_offline_115", False)
                and getattr(p115, "cookie", "")):
            try:
                eps = self._p115_eps(items, vod)
            except Exception:
                eps = []
            if eps:
                lines.append(("115网盘", eps))
        if not lines:
            return
        froms = [x for x in (vod.get("vod_play_from") or "").split("$$$") if x]
        urls = [x for x in (vod.get("vod_play_url") or "").split("$$$") if x]
        names = [x for x, _ in lines]
        vod["vod_play_from"] = "$$$".join(names + froms)
        vod["vod_play_url"] = "$$$".join(
            ["#".join(eps) for _, eps in lines] + urls)
        if "115网盘" in names:
            self._p115_prewarm_async(items)

    def searchContent(self, key, quick=False, pg="1"):
        key = str(key or "").strip()
        if not key:
            return {"list": [], "page": 1, "pagecount": 1,
                "limit": 0, "total": 0}
        try:
            page = int(pg)
        except (TypeError, ValueError):
            page = 1
        result = []
        seen = set()
        if page == 1:
            try:
                data = search_data(key, 1)
                for v in (data.get("list") or []):
                    vid = v.get("vod_id") or ""
                    if vid and vid not in seen:
                        seen.add(vid)
                        result.append(v)
            except Exception:
                pass
        return {"list": result, "page": 1, "pagecount": 1,
            "limit": len(result) or 24, "total": len(result)}

    def playerContent(self, flag, ids, vipFlags=None):
        header = {'User-Agent': self.ua, 'Referer': self.site_referer}
        if isinstance(ids, (list, tuple)):
            pid = str(ids[0]) if ids else ''
        else:
            pid = str(ids or '')
        try:
            if (pid.startswith(PAN115_FILE_PREFIX)
                or pid.startswith(OFF_PREFIX_115)
                or pid.startswith('115off:')):
                return self.p115.playerContent(flag, ids, vipFlags)

            if pid.startswith('magnet:'):
                return {'parse': 0, 'jx': 0, 'playUrl': '',
                    'url': pid, 'header': header}

            if pid.startswith('http'):
                # 关键：播放器常把脚本上次返回的网盘 CDN 直链缓存下来，
                # 下次点播直接拿这条 http 地址，绕过 playerContent 的网盘分支，
                # 删除链一次都不触发。这里识别 115 直链并补上"记本集/删上一部"。
                try:
                    p115 = getattr(self, 'p115', None)
                    if p115 is not None and '115cdn.net' in pid:
                        p115.note_from_cdn_url(pid)
                except Exception:
                    pass
                # 播放器若把首点桥接地址原样传回，必须保留 115 直链头：
                # 302 到 CDN 直链后播放器原样携带 UA/Cookie，缺了会 403
                if '/proxy?' in pid and 'do=niuc115' in pid:
                    try:
                        p115 = getattr(self, 'p115', None)
                        if p115 is not None:
                            return p115._115_bridge_result(
                                '', '', header_url=pid)
                    except Exception:
                        pass
                r = {'parse': 0, 'jx': 0, 'playUrl': '',
                    'url': pid, 'header': header}
                if '.m3u8' in pid:
                    r['format'] = 'application/x-mpegURL'
                return r

            return {'parse': 0, 'jx': 0, 'playUrl': '', 'url': '',
                'header': header, 'msg': '无法解析该播放地址'}
        except Exception as e:
            return {'parse': 0, 'jx': 0, 'playUrl': '', 'url': '',
                'header': header, 'msg': '播放失败: ' + str(e)}

    def localProxy(self, param):
        if isinstance(param, str):
            try:
                param = json.loads(param)
            except Exception:
                param = {}
        if not isinstance(param, dict):
            param = {}
        # 115 首点桥接：播放器请求 do=niuc115 时交给 p115 处理
        _do = _to_text(param.get('do'))
        _blob = _to_text(param.get('url') or '')
        if _do == 'niuc115' or 'do=niuc115' in _blob:
            try:
                return self.p115._115_bridge_serve(param)
            except Exception as e:
                return [503, 'text/plain',
                        ('115桥接异常: %s' % e).encode('utf-8'), {}]
        url = param.get('url') or ''
        if '@' in url:
            url = url.split('@', 1)[0]
        if not url or not url.startswith('http'):
            return [404, 'text/plain', b'Not Found', {}]
        hit = self._proxy_cache.get(url)
        if hit is not None:
            return [200, hit[0], hit[1],
                {'Access-Control-Allow-Origin': '*'}]
        try:
            headers = {
                'User-Agent': self.ua,
                'Referer': self.site_referer,
                'Accept': '*/*',
            }
            if requests is not None and _NET_PROXIES and _PROXY_MEDIA:
                r = requests.get(url, headers=headers, timeout=self.timeout,
                    proxies=_NET_PROXIES)
                body = r.content
                mime = r.headers.get('Content-Type') or ''
            else:
                req = urllib.request.Request(url, headers=headers)
                opener = _urllib_opener() if _PROXY_MEDIA else None
                if opener is not None:
                    with opener.open(req, timeout=self.timeout) as resp:
                        body = resp.read()
                        mime = resp.headers.get('Content-Type') or ''
                else:
                    with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                        body = resp.read()
                        mime = resp.headers.get('Content-Type') or ''
            low = url.split('?')[0].lower()
            guess = ''
            if low.endswith('.m3u8'):
                guess = 'application/vnd.apple.mpegurl'
            elif low.endswith('.ts'):
                guess = 'video/mp2t'
            elif low.endswith('.key'):
                guess = 'application/octet-stream'
            elif low.endswith('.jpg') or low.endswith('.jpeg'):
                guess = 'image/jpeg'
            elif low.endswith('.png'):
                guess = 'image/png'
            elif low.endswith('.webp'):
                guess = 'image/webp'
            if guess and (not mime or 'octet-stream' in mime
                or 'text/plain' in mime):
                mime = guess
            if not mime:
                mime = 'application/octet-stream'
            if (len(body) <= 1024 * 1024
                and self._proxy_cache_size <= 8 * 1024 * 1024
                and len(self._proxy_cache) < 256):
                self._proxy_cache[url] = (mime, body)
                self._proxy_cache_size += len(body)
            return [200, mime, body,
                {'Access-Control-Allow-Origin': '*'}]
        except Exception:
            return [502, 'text/plain', b'proxy error', {}]

    def manualVideoCheck(self):
        return False

    def isVideoFormat(self, url):
        return False

    def action(self, action):
        return {}

    def destroy(self):
        self._entity_stop = True
        self._entity_event.set()
        self._home_videos_cache = None
        _api_cache.clear()
        try:
            self.p115.destroy()
        except Exception:
            pass
        return None

    def _fix_url(self, url):
        if not url:
            return ''
        url = str(url)
        if url.startswith('//'):
            url = 'https:' + url
        if not url.startswith('http'):
            return url
        if 'tp.spfcas.com/rhe951l4q/' in url:
            url = url.replace('tp.spfcas.com/rhe951l4q/',
                'c0.jdbstatic.com/')
        if 'jdbstatic.com/' in url and '@User-Agent=' not in url:
            url = ('%s@Referer=%s@User-Agent=%s'
                % (url, self.site_referer, self.ua))
        return url

    def _p6_eps_label(self, it, used):
        raw = str(it.get('label') or '')
        safe = ''.join(' ' if c in '$#&?=:|\\/\n\r\t' else c for c in raw)
        safe = ' '.join(safe.split())[:40]
        h = str(it.get('hash') or '')[:8]
        if not safe:
            safe = ('资源[%s]' % h) if h else '资源'
        if safe not in used:
            used.add(safe)
            return safe
        cand = ('%s [%s]' % (safe, h)) if h else safe
        if cand not in used:
            used.add(cand)
            return cand
        n = 2
        while True:
            cand2 = '%s (%d)' % (cand, n)
            if cand2 not in used:
                used.add(cand2)
                return cand2
            n += 1

    def _p115_eps(self, items, vod=None):
        if not items:
            return []
        file_cache = getattr(self.p115, '_cache_115_file', None) or {}
        title = _to_text((vod or {}).get('vod_name') or '')
        # 与 build_detail/detailContent 同一提取：【ABF-376】/正文中的番号也能提
        number = extract_vod_number(title)
        if number:
            # 剥离 title 中已抽出的番号前缀（含 [ABP-123] / 【ABF-376】形式），
            # 避免 _115_new_name 番号前置时双写（javdbui 的 number 来自
            # API 字段与 title 独立，无此问题；NIUC 从 title 抽取需自剥）。
            title = re.sub(
                r'^[\[【(（]?\s*%s\s*[\]】)）]?' % re.escape(number),
                '', title, count=1, flags=re.I).strip(' \t-–—|_') or title
        eps = []
        used = set()
        warm = []
        # 详情页一次性把已离线任务的 pickcode 取出来（任务列表已有缓存），
        # 让播放地址直接带 pickcode：首点只需一次取链，避免播放时才扫任务
        # 列表/列目录（盒子端这一步就要十几秒，正是"第一次转圈"的主因）。
        task_pc = {}
        try:
            # 首开正确性：详情挂源时强制刷新任务列表，避免 ttl 缓存
            # 拿到「还在下载」的旧列表，导致刚离线完的 pc 取不到、
            # 简介要等第二次点开才显示「115已离线成功」。
            try:
                self.p115._115_invalidate_task_list()
            except Exception:
                pass
            for t in (self.p115._115_cached_task_list(ttl=0) or []):
                try:
                    done, failed, pct, msg, pc_t = self.p115._115_task_detail(t)
                    if done and pc_t:
                        hh = _to_text(t.get('info_hash')).lower()
                        if hh:
                            task_pc[hh] = pc_t
                            # 任务已完成即记成功：播放前首开简介就能显示
                            try:
                                self.p115._115_offline_ok[hh] = True
                            except Exception:
                                pass
                            # 后台下完但尚未 tidy：详情首开补一次，
                            # 把命名文件移出任务夹 → 云下载根单独可见
                            try:
                                tname = _to_text(t.get('name') or '')
                                tnum = number
                                if not tnum and tname:
                                    tnum = extract_vod_number(tname)
                                if tname or tnum:
                                    self.p115._115_tidy_async(
                                        pc_t, tname, '', tnum)
                            except Exception:
                                pass
                except Exception:
                    continue
        except Exception:
            task_pc = {}
        # 搜盘兜底：任务列表已清空、内存/磁盘无 hash→pc 时，
        # 按番号在网盘找已命名视频 → 补 tidy 移到云下载根；
        # 单集时直接挂 pan115f，首开简介也能靠 pan115f 命中。
        search_pc = ''
        if number and not any(
                (file_cache.get(str(it.get('hash') or '').lower())
                 or (self.p115._115_disk_get_pc(
                     str(it.get('hash') or '').lower())
                     if it.get('hash') else '')
                 or task_pc.get(str(it.get('hash') or '').lower()))
                for it in items):
            try:
                search_pc, _se = self.p115._115_pick_from_search(number)
            except Exception:
                search_pc = ''
        if search_pc:
            try:
                self.p115._115_tidy_async(search_pc, title, '', number)
            except Exception:
                pass
            if len(items) == 1:
                try:
                    hh0 = str(items[0].get('hash') or '').lower()
                    if hh0:
                        self.p115._115_offline_ok[hh0] = True
                        self.p115._115_disk_put(
                            hh0, pc=search_pc, ok=True)
                except Exception:
                    pass
        for it in items:
            hl = str(it.get('hash') or '').lower()
            pc = file_cache.get(hl)
            if not pc and hl:
                try:
                    pc = self.p115._115_disk_get_pc(hl)
                except Exception:
                    pc = ''
            if not pc and hl:
                pc = task_pc.get(hl) or ''
            if not pc and search_pc and len(items) == 1:
                pc = search_pc
            if pc and hl:
                # 命中可播 pc 即记成功（与 monitor/播放路径对齐）
                try:
                    self.p115._115_offline_ok[hl] = True
                except Exception:
                    pass
                # file_cache/disk 命中但任务列表没走到时，同样补 tidy，
                # 保证命名文件移出任务夹 → 云下载根单独可见
                try:
                    self.p115._115_tidy_async(pc, title, '', number)
                except Exception:
                    pass
            # 已命名文件：label 改用磁盘真实文件名，单独显示
            # （磁盘 n 按 hash；_115_pc_name 按 pickcode 兜底）
            fname = ''
            if pc:
                try:
                    fname = _to_text(
                        (self.p115._115_disk_data.get("n") or {}).get(hl))
                    if not fname:
                        fname = _to_text(
                            self.p115._115_pc_name.get(str(pc)) or '')
                except Exception:
                    fname = ''
            if pc and fname:
                label = self._p6_eps_label(
                    {"label": fname, "hash": hl}, used)
            else:
                label = self._p6_eps_label(it, used)
            if pc:
                # 把 pickcode -> hash 记下来，播放时才能找回 fid 触发删除
                try:
                    self.p115._115_pc_hash[str(pc)] = hl
                except Exception:
                    pass
                # 关键：把 hash 直接内嵌进播放地址（pan115f:<pc>@<hash>）。
                # 否则播放时只能靠 _115_hash_of_pc 反查，而"刚离线完、还没播过"
                # 的集数磁盘缓存里没有这条映射，反查得到空 hash，
                # _note_115_played 会直接 return，整条删除链路又被短路。
                if hl:
                    eps.append('%s$%s%s@%s'
                               % (label, PAN115_FILE_PREFIX, pc, hl))
                else:
                    eps.append('%s$%s%s' % (label, PAN115_FILE_PREFIX, pc))
                if hl:
                    # 已离线集：交给后台预热直链，首点直接命中缓存
                    warm.append((hl, pc))
            else:
                # 对齐 javdbui：id 内嵌 title/label/number，播放时先搜网盘再转存
                payload = {"m": str(it.get('magnet') or '')}
                if title:
                    payload["t"] = title
                if label:
                    payload["l"] = label
                if number:
                    payload["n"] = number
                b64 = base64.b64encode(
                    json.dumps(payload, ensure_ascii=False).encode('utf-8')
                ).decode('ascii')
                eps.append('%s$%s%s' % (label, OFF_PREFIX_115, b64))
        if warm:
            try:
                self.p115._115_prewarm_urls(warm)
            except Exception:
                pass
        return eps

    def _p115_prewarm_async(self, items):
        try:
            p115 = getattr(self, 'p115', None)
            if p115 is None or not getattr(p115, 'enable_offline_115', False):
                return
            if not getattr(p115, 'enable_offline_prewarm', False):
                return
            if not getattr(p115, 'cookie', ''):
                return
            try:
                count = int(getattr(p115, 'pan115_prewarm_count', 1) or 0)
            except Exception:
                count = 1
            if count <= 0:
                return
            task_cache = getattr(p115, '_cache_115_task', {}) or {}
            active = 0
            for t in task_cache.values():
                if isinstance(t, dict) and t.get('state') in (
                        'submitted', 'downloading', 'resolving'):
                    active += 1
            if active >= PAN115_MAX_TRACKED:
                return
            now = time.time()
            url_cache = getattr(p115, '_cache_115_url', {}) or {}
            file_cache = getattr(p115, '_cache_115_file', {}) or {}
            last_submit = getattr(p115, '_115_last_submit', {}) or {}
            sent = 0
            for it in (items or []):
                if sent >= count:
                    break
                h = str(it.get('hash') or '')
                hl = h.lower()
                if not hl:
                    continue
                if url_cache.get(hl) or file_cache.get(hl):
                    continue
                t = task_cache.get(hl)
                if isinstance(t, dict) and t.get('state') in (
                        'submitted', 'downloading', 'resolving',
                        'done', 'failed'):
                    continue
                if now - last_submit.get(hl, 0) < PAN115_SUBMIT_COOLDOWN:
                    continue
                if active + sent >= PAN115_MAX_TRACKED:
                    break
                magnet = 'magnet:?xt=urn:btih:' + h
                try:
                    threading.Thread(target=p115._115_prewarm,
                        args=(magnet,), daemon=True).start()
                except Exception:
                    return
                sent += 1
        except Exception:
            pass


