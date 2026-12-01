#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Kawalski - veb-sayt xavfsizlik razvedkasi (O'zbek tilida hisobot)

  FAQAT o'zingizga tegishli yoki yozma ruxsat olingan tizimlarda ishlating!

Ishlatish:
    python3 kawalski.py                     # interaktiv menyu
    python3 kawalski.py example.com         # nishon bilan menyu
    python3 kawalski.py example.com -m 1    # to'g'ridan-to'g'ri port skaner
    python3 kawalski.py example.com -m 7 -y # to'liq skan, savolsiz
"""
import argparse
import datetime
import ipaddress
import os
import random
import re
import socket
import ssl
import string
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from email.message import Message
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import urldefrag, urljoin, urlparse
from urllib.request import Request, urlopen

VERSION = "1.0"

# ---------------------------------------------------------------- terminal
if os.name == "nt":
    os.system("")  # Windows terminalida ANSI ranglarni yoqish
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


class C:
    R, G, Y, B, M, CY, W, D = ("\033[91m", "\033[92m", "\033[93m", "\033[94m",
                               "\033[95m", "\033[96m", "\033[97m", "\033[90m")
    BOLD, X = "\033[1m", "\033[0m"


if not sys.stdout.isatty() or os.environ.get("NO_COLOR"):
    for _k in ("R", "G", "Y", "B", "M", "CY", "W", "D", "BOLD", "X"):
        setattr(C, _k, "")

ANSI_RE = re.compile(r"\033\[[0-9;]*m")
REPORT = []  # hisobot uchun barcha chiqishlar


def out(s=""):
    print(s)
    REPORT.append(ANSI_RE.sub("", s))


def ok(s):   out(f"  {C.G}[+]{C.X} {s}")
def warn(s): out(f"  {C.Y}[!]{C.X} {s}")
def bad(s):  out(f"  {C.R}[-]{C.X} {s}")
def info(s): out(f"  {C.CY}[*]{C.X} {s}")


def section(title):
    out("")
    out(f"{C.D}{'─' * 70}{C.X}")
    out(f"  {C.BOLD}{C.CY}{title}{C.X}")
    out(f"{C.D}{'─' * 70}{C.X}")


# ---------------------------------------------------------------- banner
LETTERS = {
    "K": [" __    __ ",
          "/  |  /  |",
          "$$ | /$$/ ",
          "$$ |/$$/  ",
          "$$  $$<   ",
          "$$$$$  \\  ",
          "$$ |$$  \\ ",
          "$$ | $$  |",
          "$$/   $$/ "],
    "A": ["  ______  ",
          " /      \\ ",
          "/$$$$$$  |",
          "$$ |__$$ |",
          "$$    $$ |",
          "$$$$$$$$ |",
          "$$ |  $$ |",
          "$$ |  $$ |",
          "$$/   $$/ "],
    "W": [" __       __ ",
          "/  |  _  /  |",
          "$$ | / \\ $$ |",
          "$$ |/$  \\$$ |",
          "$$ /$$$  $$ |",
          "$$ $$/$$ $$ |",
          "$$$$/  $$$$ |",
          "$$$/    $$$ |",
          "$$/      $$/ "],
    "L": [" __       ",
          "/  |      ",
          "$$ |      ",
          "$$ |      ",
          "$$ |      ",
          "$$ |      ",
          "$$ |_____ ",
          "$$       |",
          "$$$$$$$$/ "],
    "S": ["  ______  ",
          " /      \\ ",
          "/$$$$$$  |",
          "$$ \\__$$/ ",
          "$$      \\ ",
          " $$$$$$  |",
          "/  \\__$$ |",
          "$$    $$/ ",
          " $$$$$$/  "],
    "I": [" ______ ",
          "/      |",
          "$$$$$$/ ",
          "  $$ |  ",
          "  $$ |  ",
          "  $$ |  ",
          " _$$ |_ ",
          "/ $$   |",
          "$$$$$$/ "],
}


def banner():
    rows = [""] * 9
    for ch in "KAWALSKI":
        g = LETTERS[ch]
        w = max(map(len, g))
        for i in range(9):
            rows[i] += g[i].ljust(w)
    print()
    for i, r in enumerate(rows):
        tail = f" {C.R}v{VERSION}{C.X}" if i == 8 else ""
        print(f"{C.G}{C.BOLD}{r}{C.X}{tail}")
    print(f"\n{C.D}        Veb-sayt xavfsizlik razvedkasi  |  O'zbek tilida hisobot{C.X}")
    print(f"{C.R}        ⚠  Faqat o'zingizga tegishli yoki ruxsat olingan tizimlar uchun!{C.X}\n")


def target_box(t):
    print(f"        {C.W}Nishon (target)  :{C.X} {C.CY}{t['host']}{C.X}")
    print(f"        {C.W}IP manzil        :{C.X} {C.CY}{t['ip']}{C.X}")
    if t.get("cdn"):
        print(f"        {C.W}CDN / Himoya     :{C.X} {C.Y}{t['cdn']}{C.X}")
    print(f"        {C.D}{'-' * 60}{C.X}")


MENU = [
    ("1", "Port skaner", "ochiq portlar, vazifasi, nega ochiq, xavf darajasi"),
    ("2", "Sayt strukturasi", "sahifalar daraxt (tree) ko'rinishida"),
    ("3", "DNS / IP / CDN", "IP manzillar, reverse DNS, MX/NS, CDN aniqlash"),
    ("4", "SSL/TLS tekshiruvi", "sertifikat, muddati, TLS versiyasi"),
    ("5", "HTTP sarlavhalar", "xavfsizlik header'lari, cookie, texnologiyalar"),
    ("6", "Sezgir fayllar", ".git, .env, backup, admin panel va h.k."),
    ("7", "TO'LIQ SKAN", "hammasini ketma-ket bajarish + hisobot"),
    ("8", "Hisobotni saqlash", "natijalarni .txt faylga yozish"),
    ("9", "Nishonni o'zgartirish", ""),
    ("0", "Chiqish", ""),
]


def show_menu():
    for key, name, desc in MENU:
        col = C.R if key == "0" else (C.M if key == "7" else C.G)
        d = f"{C.D}- {desc}{C.X}" if desc else ""
        print(f"        {col}[{key}]{C.X} {C.W}{name:<22}{C.X} {d}")
    print()


# ---------------------------------------------------------------- port ma'lumotlari
# port: (xizmat, vazifasi, nega ochiq bo'ladi, xavf, tavsiya)
PORTS = {
    20:    ("FTP-data", "FTP orqali fayl ma'lumotlarini uzatish kanali.",
            "FTP server ishlayotgani uchun.", "YUQORI", "SFTP ga o'ting."),
    21:    ("FTP", "Fayl uzatish. Login/parol shifrlanmagan holda yuboriladi.",
            "Hosting fayllarini yuklash uchun FTP server qo'yilgan.", "YUQORI",
            "SFTP/FTPS ga o'ting, anonim kirishni o'chiring, kerak bo'lmasa yoping."),
    22:    ("SSH", "Serverni masofadan boshqarish (shifrlangan).",
            "Administrator serverga terminal orqali ulanishi uchun.", "O'RTA",
            "Parol o'rniga kalit ishlating, root kirishni o'chiring, fail2ban, IP cheklov."),
    23:    ("Telnet", "Eski masofaviy boshqaruv. Hamma narsa ochiq matnda ketadi.",
            "Eski qurilma (router/kamera) yoki unutilgan xizmat.", "YUQORI",
            "Darhol o'chiring, o'rniga SSH ishlating."),
    25:    ("SMTP", "Email yuborish/qabul qilish serveri.",
            "Serverda pochta xizmati ishlayapti.", "O'RTA",
            "Open relay yo'qligini tekshiring, autentifikatsiya va TLS yoqing."),
    53:    ("DNS", "Domen nomlarini IP manzilga aylantiradi.",
            "Server o'zi DNS server vazifasini bajaryapti.", "O'RTA",
            "Zone transfer (AXFR) ni cheklang, ochiq rekursiyani yoping."),
    80:    ("HTTP", "Oddiy veb-sayt (shifrlanmagan).",
            "Sayt brauzerda ochilishi uchun.", "PAST",
            "Barcha so'rovlarni HTTPS ga yo'naltiring (301 redirect)."),
    110:   ("POP3", "Email olish (eski, shifrlanmagan).",
            "Pochta serveri eski protokolni qo'llab-quvvatlaydi.", "YUQORI",
            "POP3S (995) ga o'ting yoki yoping."),
    111:   ("RPCbind", "Linux RPC xizmatlari ro'yxati (NFS bilan bog'liq).",
            "Odatiy Linux o'rnatmasida avtomatik yoqilgan.", "YUQORI",
            "Firewall orqali tashqaridan yoping."),
    135:   ("MS-RPC", "Windows RPC xizmati.",
            "Windows server firewall'siz internetga chiqarilgan.", "YUQORI",
            "Firewall orqali tashqaridan yoping."),
    139:   ("NetBIOS", "Windows fayl almashish (eski).",
            "Windows fayl almashish yoqilgan.", "YUQORI", "Internetga ochmang."),
    143:   ("IMAP", "Email olish (shifrlanmagan).",
            "Pochta serveri ishlayapti.", "O'RTA", "IMAPS (993) ishlating."),
    161:   ("SNMP", "Tarmoq qurilmalarini monitoring qilish.",
            "Router/server monitoring uchun yoqilgan.", "YUQORI",
            "'public' community'ni o'zgartiring, SNMPv3 ishlating, tashqaridan yoping."),
    389:   ("LDAP", "Foydalanuvchilar katalogi (Active Directory).",
            "Domen kontroller yoki katalog xizmati.", "YUQORI", "Internetga ochmang, LDAPS ishlating."),
    443:   ("HTTPS", "Shifrlangan veb-sayt.",
            "Sayt xavfsiz (SSL) ishlashi uchun - bu normal holat.", "PAST",
            "TLS 1.2+ va amaldagi sertifikat ishlatilayotganini tekshiring."),
    445:   ("SMB", "Windows fayl almashish. EternalBlue, WannaCry shu port orqali tarqalgan.",
            "Windows fayl almashish firewall'siz ochiq qolgan.", "YUQORI",
            "Internetga HECH QACHON ochmang."),
    465:   ("SMTPS", "Shifrlangan email yuborish.", "Pochta serveri.", "PAST", "Odatda xavfsiz."),
    587:   ("SMTP-Submission", "Email yuborish (STARTTLS).", "Pochta mijozlari xat yuborishi uchun.",
            "PAST", "Autentifikatsiya majburiy bo'lsin."),
    993:   ("IMAPS", "Shifrlangan email olish.", "Pochta serveri.", "PAST", "Odatda xavfsiz."),
    995:   ("POP3S", "Shifrlangan email olish.", "Pochta serveri.", "PAST", "Odatda xavfsiz."),
    1080:  ("SOCKS", "Proksi server.", "Proksi xizmati o'rnatilgan.", "YUQORI",
            "Ochiq proksi bo'lsa darhol yoping - boshqalar sizning IP'ingizdan foydalanadi."),
    1433:  ("MSSQL", "Microsoft SQL ma'lumotlar bazasi.",
            "Baza tashqi ilovalar ulanishi uchun ochilgan.", "YUQORI",
            "Faqat ichki tarmoq/VPN orqali ruxsat bering."),
    1521:  ("Oracle DB", "Oracle ma'lumotlar bazasi.", "Baza tashqariga ochilgan.", "YUQORI",
            "Internetga ochmang."),
    2049:  ("NFS", "Tarmoq fayl tizimi.", "Fayl ulashish uchun.", "YUQORI", "Internetga ochmang."),
    2082:  ("cPanel", "cPanel hosting boshqaruv paneli (HTTP).", "Hosting paneli.", "O'RTA",
            "Kuchli parol va 2FA; HTTPS (2083) ishlating."),
    2083:  ("cPanel-SSL", "cPanel hosting boshqaruv paneli (HTTPS).", "Hosting paneli.", "O'RTA",
            "Kuchli parol va 2FA yoqing."),
    2375:  ("Docker API", "Docker boshqaruvi. Autentifikatsiyasiz bo'lsa serverni to'liq egallash mumkin.",
            "Docker masofaviy boshqaruv uchun noto'g'ri sozlangan.", "YUQORI",
            "Darhol yoping yoki TLS (2376) bilan himoyalang."),
    3000:  ("Dev-server", "Node.js/React/Grafana kabi ilovalar.",
            "Ishlab chiqish serveri yoki Grafana ochiq qolgan.", "O'RTA",
            "Reverse proxy orqasiga oling yoki yoping."),
    3306:  ("MySQL", "MySQL/MariaDB ma'lumotlar bazasi.",
            "Baza bind-address=0.0.0.0 bilan sozlangan.", "YUQORI",
            "Faqat localhost yoki VPN orqali ruxsat bering."),
    3389:  ("RDP", "Windows masofaviy ish stoli. Brute-force va ransomware'ning asosiy nishoni.",
            "Administrator Windows serverga masofadan ulanishi uchun.", "YUQORI",
            "VPN/RD Gateway orqasiga oling, NLA va MFA yoqing."),
    5000:  ("Flask/UPnP", "Python Flask dev-server yoki UPnP.", "Ishlab chiqish serveri ochiq qolgan.",
            "O'RTA", "Production'da dev-server ishlatmang."),
    5432:  ("PostgreSQL", "PostgreSQL ma'lumotlar bazasi.", "Baza tashqariga ochilgan.", "YUQORI",
            "Faqat ichki tarmoqda bo'lsin, pg_hba.conf ni cheklang."),
    5900:  ("VNC", "Masofaviy ekran ulashish, ko'pincha kuchsiz parol bilan.",
            "Masofaviy yordam uchun o'rnatilgan.", "YUQORI", "SSH tunnel/VPN orqali ishlating."),
    5984:  ("CouchDB", "CouchDB ma'lumotlar bazasi.", "Baza tashqariga ochilgan.", "YUQORI",
            "Internetga ochmang, admin parol qo'ying."),
    6379:  ("Redis", "Tezkor kesh bazasi, ko'pincha parolsiz.", "Redis bind sozlamasi ochiq.", "YUQORI",
            "Internetga ochmang, requirepass va bind 127.0.0.1 qiling."),
    8000:  ("HTTP-alt", "Muqobil veb-server (ko'pincha test/dev).", "Test yoki ichki ilova.", "O'RTA",
            "Ishlab chiqish serveri bo'lsa yoping."),
    8080:  ("HTTP-proxy", "Muqobil veb-server, proksi yoki admin panel (Tomcat, Jenkins).",
            "Ilova serveri yoki admin panel.", "O'RTA", "Admin panellarni parol/IP bilan himoyalang."),
    8443:  ("HTTPS-alt", "Muqobil shifrlangan veb-server (Plesk, admin panellar).",
            "Boshqaruv paneli yoki ikkinchi sayt.", "PAST", "Sertifikat va kirish huquqini tekshiring."),
    8888:  ("HTTP-alt", "Jupyter Notebook yoki muqobil veb-server.", "Dev muhit ochiq qolgan.", "O'RTA",
            "Jupyter bo'lsa tokensiz qoldirmang."),
    9000:  ("PHP-FPM/Portainer", "PHP-FPM yoki Portainer/SonarQube paneli.", "Ichki xizmat ochiq qolgan.",
            "YUQORI", "Tashqaridan yoping."),
    9200:  ("Elasticsearch", "Qidiruv bazasi, ko'pincha autentifikatsiyasiz.", "Baza tashqariga ochilgan.",
            "YUQORI", "Internetga ochmang, xpack security yoqing."),
    11211: ("Memcached", "Kesh xizmati. DDoS kuchaytirish uchun suiiste'mol qilinadi.",
            "Kesh tashqariga ochilgan.", "YUQORI", "Internetga ochmang, UDP ni o'chiring."),
    27017: ("MongoDB", "MongoDB bazasi, ko'pincha autentifikatsiyasiz.", "Baza bind_ip=0.0.0.0.", "YUQORI",
            "Internetga ochmang, auth yoqing."),
}
RISK_ORDER = {"YUQORI": 0, "O'RTA": 1, "PAST": 2, "NOMA'LUM": 3}
RISK_COL = {"YUQORI": C.R, "O'RTA": C.Y, "PAST": C.G, "NOMA'LUM": C.D}
RISK_ICON = {"YUQORI": "🔴", "O'RTA": "🟠", "PAST": "🟢", "NOMA'LUM": "⚪"}

CF_RANGES = [ipaddress.ip_network(n) for n in (
    "173.245.48.0/20", "103.21.244.0/22", "103.22.200.0/22", "103.31.4.0/22",
    "141.101.64.0/18", "108.162.192.0/18", "190.93.240.0/20", "188.114.96.0/20",
    "197.234.240.0/22", "198.41.128.0/17", "162.158.0.0/15", "104.16.0.0/13",
    "104.24.0.0/14", "172.64.0.0/13", "131.0.72.0/22")]


# ---------------------------------------------------------------- HTTP yordamchilar
UA = f"Kawalski/{VERSION} (security audit)"
_CTX = ssl.create_default_context()
_CTX.check_hostname = False
_CTX.verify_mode = ssl.CERT_NONE


def fetch(url, timeout=8, method="GET", max_body=600_000):
    """(status, body, headers, final_url) qaytaradi."""
    req = Request(url, headers={"User-Agent": UA}, method=method)
    try:
        with urlopen(req, timeout=timeout, context=_CTX) as r:
            ctype = r.headers.get("Content-Type", "")
            body = ""
            if method == "GET" and any(x in ctype for x in ("html", "xml", "text", "json")):
                body = r.read(max_body).decode(errors="ignore")
            return r.status, body, r.headers, r.geturl()
    except HTTPError as e:
        try:
            body = e.read(max_body).decode(errors="ignore")
        except Exception:
            body = ""
        return e.code, body, e.headers or Message(), url
    except Exception:
        return None, "", Message(), url


def base_url(t):
    return t.get("base") or f"https://{t['host']}/"


def detect_base(t):
    """Sayt https yoki http da ishlashini aniqlaydi."""
    for scheme in ("https", "http"):
        st, _, h, final = fetch(f"{scheme}://{t.get('web', t['host'])}/", timeout=6)
        if st:
            p = urlparse(final)
            t["base"] = f"{p.scheme}://{p.netloc}/"
            t["headers"] = h
            return
    t["base"] = None


def detect_cdn(ip, headers):
    try:
        if any(ipaddress.ip_address(ip) in n for n in CF_RANGES):
            return "Cloudflare"
    except ValueError:
        pass
    if headers is None:
        return None
    h = {k.lower(): v for k, v in headers.items()}
    srv = h.get("server", "").lower()
    if "cf-ray" in h or "cloudflare" in srv:
        return "Cloudflare"
    if "x-amz-cf-id" in h or "cloudfront" in h.get("via", "").lower():
        return "Amazon CloudFront"
    if "x-fastly-request-id" in h or "fastly" in h.get("x-served-by", "").lower():
        return "Fastly"
    if "akamai" in srv or any(k.startswith("x-akamai") for k in h):
        return "Akamai"
    if "x-sucuri-id" in h or "sucuri" in srv:
        return "Sucuri WAF"
    if "ddos-guard" in srv:
        return "DDoS-Guard"
    if "x-vercel-id" in h:
        return "Vercel"
    return None


# ================================================================= [1] PORT SKANER
def parse_ports(spec):
    if spec == "top":
        return sorted(PORTS)
    ports = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            ports.update(range(int(a), int(b) + 1))
        else:
            ports.add(int(part))
    return sorted(p for p in ports if 0 < p < 65536)


def grab_banner(sock, host, port):
    try:
        sock.settimeout(1.5)
        if port in (80, 8000, 8080, 8888, 3000, 5000, 2082):
            sock.sendall(f"HEAD / HTTP/1.0\r\nHost: {host}\r\n\r\n".encode())
            data = sock.recv(1024).decode(errors="ignore")
            srv = re.search(r"(?im)^server:\s*(.+)$", data)
            first = data.split("\r\n")[0]
            return f"{first} | Server: {srv.group(1).strip()}" if srv else first
        try:
            data = sock.recv(200)
        except socket.timeout:
            data = b""
        if not data and port not in (443, 8443, 465, 993, 995, 2083):
            # jim turgan xizmat - HTTP ekanini tekshiramiz
            sock.sendall(f"HEAD / HTTP/1.0\r\nHost: {host}\r\n\r\n".encode())
            data = sock.recv(1024)
        text = data.decode(errors="ignore")
        srv = re.search(r"(?im)^server:\s*(.+)$", text)
        first = text.strip().split("\n")[0].strip()
        return f"{first} | Server: {srv.group(1).strip()}" if srv else first
    except Exception:
        return ""


def scan_port(host, ip, port, timeout):
    try:
        with socket.create_connection((ip, port), timeout=timeout) as s:
            return port, True, grab_banner(s, host, port)
    except Exception:
        return port, False, ""


def choose_ports(interactive):
    if not interactive:
        return "top"
    print(f"\n        {C.G}[1]{C.X} Mashhur portlar ({len(PORTS)} ta) {C.D}- tez{C.X}")
    print(f"        {C.G}[2]{C.X} 1-1024 {C.D}- o'rtacha{C.X}")
    print(f"        {C.G}[3]{C.X} 1-65535 {C.D}- to'liq, sekin{C.X}")
    print(f"        {C.G}[4]{C.X} O'zim kiritaman (masalan: 80,443,8000-8100)")
    c = ask("Tanlang [1]: ") or "1"
    return {"1": "top", "2": "1-1024", "3": "1-65535"}.get(c) or ask("Portlar: ") or "top"


def module_ports(t, opts, interactive=True):
    section(f"[1] PORT SKANER  —  {t['host']} ({t['ip']})")
    try:
        ports = parse_ports(choose_ports(interactive) if opts.ports is None else opts.ports)
    except ValueError:
        bad("Port formati noto'g'ri.")
        return
    info(f"{len(ports)} ta port tekshirilmoqda (threads={opts.threads}, timeout={opts.timeout}s)...")
    if t.get("cdn"):
        warn(f"Sayt {t['cdn']} orqasida. Ko'rinadigan portlar CDN serveriniki, asl server emas!")

    found, done, start = [], 0, time.time()
    with ThreadPoolExecutor(max_workers=opts.threads) as ex:
        futs = [ex.submit(scan_port, t["host"], t["ip"], p, opts.timeout) for p in ports]
        for f in as_completed(futs):
            done += 1
            port, is_open, banner_ = f.result()
            if is_open:
                found.append((port, banner_))
            if done % 50 == 0 or done == len(ports):
                pct = done * 100 // len(ports)
                sys.stdout.write(f"\r  {C.D}[{'#' * (pct // 4):<25}] {pct}%  ochiq: {len(found)}{C.X}")
                sys.stdout.flush()
    print()
    info(f"Skan {time.time() - start:.1f} soniyada tugadi. Ochiq portlar: {C.BOLD}{len(found)}{C.X}")
    out("")

    rows = []
    for port, banner_ in found:
        name, desc, why, risk, advice = PORTS.get(port, (
            "Noma'lum", "Bu port standart ro'yxatda yo'q.",
            "Maxsus ilova yoki nostandart sozlama.", "NOMA'LUM",
            "Qaysi dastur ishlatayotganini aniqlang (ss -tlnp), kerak bo'lmasa yoping."))
        if port not in PORTS and banner_:
            b = banner_.upper()
            if b.startswith("HTTP/"):
                name, desc, risk = "HTTP (nostandart)", "Nostandart portdagi veb-server.", "O'RTA"
                why = "Test/dev server, admin panel yoki ichki ilova."
                advice = "Ommaga kerak bo'lmasa yoping yoki reverse proxy orqasiga oling."
            elif b.startswith("SSH-"):
                name, desc, risk = "SSH (nostandart)", "Nostandart portdagi SSH server.", "O'RTA"
                why = "Botlardan yashirish uchun port o'zgartirilgan."
                advice = "Kalit bilan kirish va fail2ban ishlating."
        rows.append((RISK_ORDER[risk], port, name, desc, why, risk, advice, banner_))
    rows.sort()

    for _, port, name, desc, why, risk, advice, banner_ in rows:
        col = RISK_COL[risk]
        out(f"  {RISK_ICON[risk]} {C.BOLD}{port}/tcp{C.X}  {C.W}{name}{C.X}  —  XAVF: {col}{C.BOLD}{risk}{C.X}")
        out(f"     {C.CY}Vazifasi  :{C.X} {desc}")
        out(f"     {C.CY}Nega ochiq:{C.X} {why}")
        out(f"     {C.CY}Tavsiya   :{C.X} {advice}")
        if banner_:
            out(f"     {C.CY}Banner    :{C.X} {C.D}{banner_[:90]}{C.X}")
        out("")

    high = sum(1 for r in rows if r[5] == "YUQORI")
    mid = sum(1 for r in rows if r[5] == "O'RTA")
    if high:
        bad(f"XULOSA: {C.R}{high} ta YUQORI xavfli{C.X} va {mid} ta o'rta xavfli port ochiq!")
    elif mid:
        warn(f"XULOSA: yuqori xavfli port yo'q, {mid} ta o'rta xavfli port bor.")
    else:
        ok("XULOSA: xavfli port topilmadi.")
    t["open_ports"] = [p for p, _ in found]


# ================================================================= [2] SAYT STRUKTURASI
class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.title, self._in_title = set(), "", False
        self.forms, self.inputs = 0, set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self.links.add(a["href"])
        elif tag in ("link", "iframe", "frame") and a.get("href" if tag == "link" else "src"):
            if tag != "link" or "alternate" in (a.get("rel") or ""):
                self.links.add(a.get("href") or a.get("src"))
        elif tag == "form":
            self.forms += 1
            if a.get("action"):
                self.links.add(a["action"])
        elif tag == "input" and a.get("type", "").lower() == "password":
            self.inputs.add("parol")
        elif tag == "input" and a.get("type", "").lower() == "file":
            self.inputs.add("fayl yuklash")
        elif tag == "title":
            self._in_title = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data.strip()


SKIP_EXT = re.compile(r"\.(jpe?g|png|gif|svg|webp|bmp|ico|css|js|mjs|map|pdf|zip|rar|7z|gz|tar|"
                      r"mp4|mp3|avi|mov|webm|woff2?|ttf|eot|otf|docx?|xlsx?|pptx?|exe|apk)$", re.I)
SENSITIVE = re.compile(r"(admin|login|signin|wp-admin|wp-login|phpmyadmin|backup|\.git|\.env|config|"
                       r"upload|dashboard|panel|api|test|dev|debug|staging|private|secret|cpanel)", re.I)


def same_site(netloc, host):
    strip = lambda h: h.lower().split(":")[0].removeprefix("www.")
    return strip(netloc) == strip(host)


def normalize(url):
    url, _ = urldefrag(url)
    p = urlparse(url)
    path = re.sub(r"/{2,}", "/", p.path or "/")
    return p._replace(path=path).geturl()


def seed_from_sitemap(base):
    urls = set()
    st, body, _, _ = fetch(urljoin(base, "/sitemap.xml"))
    if st == 200 and body:
        locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", body)
        for loc in locs[:300]:
            if loc.endswith(".xml"):  # sitemap index
                st2, b2, _, _ = fetch(loc)
                if st2 == 200:
                    urls.update(re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", b2)[:300])
            else:
                urls.add(loc)
    return urls


def robots_disallow(base):
    st, body, _, _ = fetch(urljoin(base, "/robots.txt"))
    if st != 200 or not body or "<html" in body.lower():
        return []
    return sorted({m.strip() for m in re.findall(r"(?im)^disallow:\s*(\S+)", body) if m.strip() != "/"})


def crawl(base, max_pages, threads=10):
    host = urlparse(base).netloc
    queue, seen, pages = [base], {base}, {}
    for u in seed_from_sitemap(base):
        u = normalize(u)
        if same_site(urlparse(u).netloc, host) and u not in seen:
            seen.add(u)
            queue.append(u)

    def work(url):
        st, body, _, _ = fetch(url)
        inf = {"status": st, "title": "", "forms": 0, "inputs": set(), "links": set()}
        if body:
            p = LinkParser()
            try:
                p.feed(body)
            except Exception:
                pass
            inf.update(title=p.title[:60], forms=p.forms, inputs=p.inputs, links=p.links)
        return url, inf

    with ThreadPoolExecutor(max_workers=threads) as ex:
        while queue and len(pages) < max_pages:
            batch = queue[:min(threads, max_pages - len(pages))]
            queue = queue[len(batch):]
            for url, inf in ex.map(work, batch):
                pages[url] = inf
                for l in inf.pop("links"):
                    full = normalize(urljoin(url, l.strip()))
                    u = urlparse(full)
                    if (u.scheme in ("http", "https") and same_site(u.netloc, host)
                            and not SKIP_EXT.search(u.path) and full not in seen):
                        seen.add(full)
                        queue.append(full)
            sys.stdout.write(f"\r  {C.D}Topildi: {len(pages)} sahifa, navbatda: {len(queue)}   {C.X}")
            sys.stdout.flush()
    print()
    return pages


def build_tree(paths):
    tree = {}
    for path in paths:
        node = tree
        for part in [p for p in path.split("/") if p]:
            node = node.setdefault(part, {})
    return tree


def render_tree(node, by_path, prefix="", cur=""):
    items = sorted(node.items(), key=lambda kv: (not kv[1], kv[0].lower()))
    for i, (name, child) in enumerate(items):
        last = i == len(items) - 1
        path = f"{cur}/{name}"
        inf = by_path.get(path) or by_path.get(path + "/")
        label = f"{C.B}{C.BOLD}{name}/{C.X}" if child else f"{C.W}{name}{C.X}"
        extra = ""
        if inf:
            st = inf["status"]
            sc = C.G if st and st < 300 else (C.Y if st and st < 400 else C.R)
            extra += f" {sc}[{st}]{C.X}"
            if inf["forms"]:
                extra += f" {C.M}📝forma{C.X}"
        if SENSITIVE.search(name):
            extra += f" {C.R}⚠ sezgir{C.X}"
        out(f"  {C.D}{prefix}{'└── ' if last else '├── '}{C.X}{label}{extra}")
        render_tree(child, by_path, prefix + ("    " if last else "│   "), path)


def module_structure(t, opts):
    section(f"[2] SAYT STRUKTURASI  —  {t['host']}")
    if not t.get("base"):
        bad("Sayt HTTP/HTTPS orqali javob bermadi.")
        return
    base = t["base"]
    info(f"Boshlang'ich URL: {base}  (maks. {opts.pages} sahifa)")
    pages = crawl(base, opts.pages)
    by_path = {}
    for url, inf in pages.items():
        p = urlparse(url).path or "/"
        if p not in by_path or (inf["status"] or 999) < (by_path[p]["status"] or 999):
            by_path[p] = inf
    info(f"Jami {len(by_path)} ta noyob sahifa topildi.\n")

    out(f"  {C.G}{C.BOLD}{urlparse(base).netloc}/{C.X}")
    render_tree(build_tree(by_path), by_path)

    out(f"\n  {C.BOLD}Sahifalar tafsiloti:{C.X}")
    for path, inf in sorted(by_path.items()):
        st = inf["status"]
        sc = C.G if st and st < 300 else (C.Y if st and st < 400 else C.R)
        notes = []
        if inf["forms"]:
            notes.append(f"forma: {inf['forms']}")
        if inf["inputs"]:
            notes.append(", ".join(sorted(inf["inputs"])))
        flag = f" {C.R}⚠ sezgir{C.X}" if SENSITIVE.search(path) else ""
        n = f" {C.M}[{'; '.join(notes)}]{C.X}" if notes else ""
        out(f"    {sc}{str(st):>4}{C.X}  {path:<45} {C.D}«{inf['title']}»{C.X}{n}{flag}")

    dis = robots_disallow(base)
    if dis:
        out(f"\n  {C.BOLD}robots.txt da yashirilgan yo'llar (Disallow):{C.X}")
        for d in dis[:40]:
            out(f"    {C.Y}•{C.X} {d}")
        info("Bu yo'llar qidiruv tizimlaridan yashirilgan, lekin hammaga ko'rinadi - "
             "maxfiy narsa qo'ymang.")
    t["pages"] = by_path


# ================================================================= [3] DNS / IP / CDN
def module_dns(t, opts):
    section(f"[3] DNS / IP / CDN  —  {t['host']}")
    v4, v6 = set(), set()
    try:
        for fam, _, _, _, sa in socket.getaddrinfo(t["host"], None):
            (v4 if fam == socket.AF_INET else v6).add(sa[0])
    except socket.gaierror:
        bad("DNS yozuvi topilmadi.")
        return
    for ip in sorted(v4):
        try:
            rdns = socket.gethostbyaddr(ip)[0]
        except Exception:
            rdns = "-"
        cdn = detect_cdn(ip, None)
        tag = f" {C.Y}({cdn}){C.X}" if cdn else ""
        ok(f"A     {ip:<18} rDNS: {rdns}{tag}")
    for ip in sorted(v6):
        ok(f"AAAA  {ip}")

    try:
        import dns.resolver  # ixtiyoriy: pip install dnspython
        for rtype in ("NS", "MX", "TXT", "CAA"):
            try:
                ans = dns.resolver.resolve(t["host"], rtype, lifetime=5)
                for r in ans:
                    ok(f"{rtype:<5} {r.to_text()[:100]}")
            except Exception:
                pass
        txt = " ".join(r.to_text() for r in _safe_resolve(dns.resolver, t["host"], "TXT"))
        dmarc = " ".join(r.to_text() for r in _safe_resolve(dns.resolver, "_dmarc." + t["host"], "TXT"))
        out("")
        (ok if "v=spf1" in txt else warn)(
            "SPF yozuvi " + ("bor" if "v=spf1" in txt else "YO'Q - domeningizdan soxta email yuborish oson"))
        (ok if "v=DMARC1" in dmarc else warn)(
            "DMARC yozuvi " + ("bor" if "v=DMARC1" in dmarc else "YO'Q - phishing himoyasi zaif"))
    except ImportError:
        info(f"NS/MX/TXT/SPF/DMARC uchun: {C.Y}pip install dnspython{C.X}")

    out("")
    if t.get("cdn"):
        warn(f"Sayt {C.BOLD}{t['cdn']}{C.X} orqasida joylashgan (CDN/WAF). "
             "Asl server IP manzili yashirilgan.")
        info("Tavsiya: asl server firewall'ida faqat CDN IP diapazonlariga ruxsat bering.")
    else:
        info("CDN/WAF aniqlanmadi - server IP manzili to'g'ridan-to'g'ri ochiq.")


def _safe_resolve(resolver, name, rtype):
    try:
        return list(resolver.resolve(name, rtype, lifetime=5))
    except Exception:
        return []


# ================================================================= [4] SSL/TLS
def module_ssl(t, opts):
    section(f"[4] SSL/TLS TEKSHIRUVI  —  {t['host']}:443")
    host = t["host"]
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((host, 443), timeout=6) as s:
            with ctx.wrap_socket(s, server_hostname=host) as ss:
                cert, ver, cipher = ss.getpeercert(), ss.version(), ss.cipher()
    except ssl.SSLCertVerificationError as e:
        bad(f"Sertifikat ISHONCHSIZ: {e.verify_message}")
        warn("Brauzerlar 'Xavfsiz emas' ogohlantirishini ko'rsatadi.")
        return
    except (socket.timeout, ConnectionRefusedError, OSError) as e:
        bad(f"443-portga ulanib bo'lmadi: {e}")
        return

    subj = dict(x[0] for x in cert.get("subject", ()))
    iss = dict(x[0] for x in cert.get("issuer", ()))
    san = [v for k, v in cert.get("subjectAltName", ()) if k == "DNS"]
    exp = ssl.cert_time_to_seconds(cert["notAfter"])
    days = int((exp - time.time()) // 86400)

    ok(f"Sertifikat ishonchli (domen mos keladi)")
    out(f"     {C.CY}Egasi (CN)   :{C.X} {subj.get('commonName', '-')}")
    out(f"     {C.CY}Beruvchi     :{C.X} {iss.get('organizationName', '-')} ({iss.get('commonName', '-')})")
    out(f"     {C.CY}Amal qiladi  :{C.X} {cert.get('notBefore')}  →  {cert.get('notAfter')}")
    out(f"     {C.CY}SAN domenlar :{C.X} {', '.join(san[:8])}{' ...' if len(san) > 8 else ''}")
    out(f"     {C.CY}Protokol     :{C.X} {ver}")
    out(f"     {C.CY}Shifr        :{C.X} {cipher[0]} ({cipher[2]} bit)")
    out("")
    if days < 0:
        bad(f"Sertifikat muddati {-days} kun oldin TUGAGAN!")
    elif days < 15:
        bad(f"Sertifikat {days} kundan keyin tugaydi - zudlik bilan yangilang!")
    elif days < 30:
        warn(f"Sertifikat {days} kundan keyin tugaydi.")
    else:
        ok(f"Sertifikat yana {days} kun amal qiladi.")
    (ok if ver in ("TLSv1.3", "TLSv1.2") else bad)(f"Asosiy protokol: {ver}")

    for name, proto in (("TLS 1.0", ssl.TLSVersion.TLSv1), ("TLS 1.1", ssl.TLSVersion.TLSv1_1)):
        try:
            c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            c.check_hostname, c.verify_mode = False, ssl.CERT_NONE
            c.minimum_version = c.maximum_version = proto
            c.set_ciphers("ALL:@SECLEVEL=0")
            with socket.create_connection((host, 443), timeout=5) as s:
                with c.wrap_socket(s, server_hostname=host):
                    bad(f"{name} qo'llab-quvvatlanadi - eskirgan, o'chiring!")
        except (ssl.SSLError, OSError, ValueError):
            ok(f"{name} o'chirilgan (yoki tekshirib bo'lmadi)")


# ================================================================= [5] HTTP SARLAVHALAR
SEC_HEADERS = {
    "Strict-Transport-Security": "Brauzerni doim HTTPS ishlatishga majburlaydi (SSL-strip hujumidan himoya).",
    "Content-Security-Policy": "Qaysi skriptlar yuklanishini cheklaydi (XSS hujumidan himoya).",
    "X-Frame-Options": "Saytni boshqa saytga iframe qilib qo'yishni taqiqlaydi (clickjacking).",
    "X-Content-Type-Options": "MIME-sniffing'ni o'chiradi (nosniff).",
    "Referrer-Policy": "Boshqa saytlarga qaysi URL ma'lumoti yuborilishini cheklaydi.",
    "Permissions-Policy": "Kamera, mikrofon, geolokatsiya kabi API'larni cheklaydi.",
}
LEAK_HEADERS = ("Server", "X-Powered-By", "X-AspNet-Version", "X-AspNetMvc-Version", "X-Generator",
                "X-Drupal-Cache", "X-Runtime", "Via")
TECH_SIGS = [
    ("WordPress", r"wp-content|wp-includes"), ("Joomla", r"/media/jui/|Joomla!"),
    ("Drupal", r"Drupal\.settings|/sites/default/files"), ("Bitrix", r"/bitrix/"),
    ("Laravel", r"laravel_session|XSRF-TOKEN"), ("Django", r"csrfmiddlewaretoken|csrftoken"),
    ("Next.js", r"__NEXT_DATA__|/_next/"), ("Nuxt.js", r"__NUXT__|/_nuxt/"),
    ("React", r"data-reactroot|react-dom"), ("Vue.js", r"data-v-[0-9a-f]{6,}|vue(\.min)?\.js"),
    ("Angular", r"ng-version="), ("jQuery", r"jquery[.-]"), ("Bootstrap", r"bootstrap(\.min)?\.(css|js)"),
    ("Google Analytics", r"googletagmanager|google-analytics"), ("Yandex Metrika", r"mc\.yandex\.ru"),
    ("Tilda", r"tilda\.ws|tildacdn"), ("Shopify", r"cdn\.shopify\.com"),
]


def module_headers(t, opts):
    section(f"[5] HTTP SARLAVHALAR VA TEXNOLOGIYALAR  —  {t['host']}")
    if not t.get("base"):
        bad("Sayt HTTP/HTTPS orqali javob bermadi.")
        return
    st, body, h, final = fetch(t["base"])
    info(f"URL: {final}  →  status {st}")
    hl = {k.lower(): v for k, v in h.items()}

    # HTTP -> HTTPS
    st80, _, _, fin80 = fetch(f"http://{t['host']}/", timeout=6)
    if st80:
        (ok if fin80.startswith("https://") else bad)(
            "HTTP → HTTPS yo'naltirish " + ("bor" if fin80.startswith("https://") else "YO'Q!"))

    out(f"\n  {C.BOLD}Xavfsizlik sarlavhalari:{C.X}")
    score = 0
    for name, why in SEC_HEADERS.items():
        if name.lower() in hl:
            score += 1
            out(f"    {C.G}✔{C.X} {name:<27} {C.D}{hl[name.lower()][:60]}{C.X}")
        else:
            out(f"    {C.R}✘{C.X} {name:<27} {C.D}{why}{C.X}")
    grade = "A" if score >= 6 else "B" if score >= 4 else "C" if score >= 2 else "F"
    gc = C.G if grade in "AB" else C.Y if grade == "C" else C.R
    out(f"    Baho: {gc}{C.BOLD}{grade}{C.X} ({score}/{len(SEC_HEADERS)})")

    out(f"\n  {C.BOLD}Ma'lumot sizib chiqishi (versiya oshkor bo'lishi):{C.X}")
    leaked = False
    for name in LEAK_HEADERS:
        if name.lower() in hl:
            leaked = True
            v = hl[name.lower()]
            has_ver = bool(re.search(r"\d+\.\d+", v))
            (warn if has_ver else info)(f"{name}: {v}" + ("  ← versiya ko'rinyapti, yashiring" if has_ver else ""))
    if not leaked:
        ok("Server texnologiyasi sarlavhalarda oshkor qilinmagan.")

    cookies = h.get_all("Set-Cookie") or []
    if cookies:
        out(f"\n  {C.BOLD}Cookie'lar:{C.X}")
        for ck in cookies:
            name = ck.split("=", 1)[0]
            low = ck.lower()
            miss = [f for f, k in (("Secure", "secure"), ("HttpOnly", "httponly"), ("SameSite", "samesite"))
                    if k not in low]
            (warn if miss else ok)(f"{name}" + (f"  — yo'q: {', '.join(miss)}" if miss else "  — xavfsiz"))

    out(f"\n  {C.BOLD}Aniqlangan texnologiyalar:{C.X}")
    found = set()
    blob = body + " " + " ".join(f"{k}: {v}" for k, v in h.items())
    for name, rx in TECH_SIGS:
        if re.search(rx, blob, re.I):
            found.add(name)
    gen = re.search(r'<meta[^>]+name=["\']generator["\'][^>]+content=["\']([^"\']+)', body, re.I)
    if gen:
        found.add(f"Generator: {gen.group(1)}")
    if t.get("cdn"):
        found.add(t["cdn"])
    if "server" in hl:
        found.add(f"Web-server: {hl['server']}")
    for f in sorted(found):
        ok(f)
    if not found:
        info("Aniqlanmadi.")
    if any("WordPress" in f for f in found):
        info("WordPress: /wp-login.php ni himoyalang, plaginlarni yangilang, xmlrpc.php ni o'chiring.")


# ================================================================= [6] SEZGIR FAYLLAR
SENSITIVE_PATHS = [
    ("/.git/HEAD", "Git repozitoriy - butun manba kodini yuklab olish mumkin!", "YUQORI", r"ref:|^[0-9a-f]{40}"),
    ("/.git/config", "Git sozlamalari", "YUQORI", r"\[core\]"),
    ("/.env", "Muhit o'zgaruvchilari - parollar, API kalitlar!", "YUQORI", r"^[A-Z_]+=|DB_|APP_KEY"),
    ("/.env.backup", ".env zaxira nusxasi", "YUQORI", r"^[A-Z_]+="),
    ("/.svn/entries", "SVN repozitoriy", "YUQORI", None),
    ("/.DS_Store", "macOS fayl ro'yxati - papka tuzilmasi oshkor", "O'RTA", None),
    ("/wp-config.php.bak", "WordPress sozlamalari zaxirasi (DB parol)", "YUQORI", r"DB_PASSWORD"),
    ("/config.php.bak", "Sozlama zaxirasi", "YUQORI", None),
    ("/backup.zip", "Sayt zaxira arxivi", "YUQORI", None),
    ("/backup.sql", "Ma'lumotlar bazasi dampi", "YUQORI", r"INSERT INTO|CREATE TABLE"),
    ("/dump.sql", "Ma'lumotlar bazasi dampi", "YUQORI", r"INSERT INTO|CREATE TABLE"),
    ("/database.sql", "Ma'lumotlar bazasi dampi", "YUQORI", r"INSERT INTO|CREATE TABLE"),
    ("/phpinfo.php", "PHP konfiguratsiyasi to'liq oshkor", "YUQORI", r"phpinfo|PHP Version"),
    ("/info.php", "PHP konfiguratsiyasi", "YUQORI", r"phpinfo|PHP Version"),
    ("/server-status", "Apache status - so'rovlar va IP'lar ko'rinadi", "O'RTA", r"Apache Server Status"),
    ("/.htaccess", "Apache sozlamalari", "O'RTA", r"Rewrite|Deny|Allow"),
    ("/web.config", "IIS sozlamalari", "O'RTA", r"<configuration"),
    ("/composer.json", "PHP kutubxonalar ro'yxati (versiyalar)", "PAST", r"\"require\""),
    ("/package.json", "Node.js kutubxonalar ro'yxati", "PAST", r"\"dependencies\""),
    ("/docker-compose.yml", "Docker sozlamalari (parollar bo'lishi mumkin)", "YUQORI", r"services:"),
    ("/admin/", "Admin panel", "O'RTA", None),
    ("/administrator/", "Joomla admin panel", "O'RTA", None),
    ("/wp-admin/", "WordPress admin", "O'RTA", None),
    ("/wp-login.php", "WordPress login", "O'RTA", None),
    ("/phpmyadmin/", "phpMyAdmin - baza boshqaruvi", "YUQORI", r"phpMyAdmin"),
    ("/adminer.php", "Adminer - baza boshqaruvi", "YUQORI", r"Adminer"),
    ("/cpanel", "cPanel", "O'RTA", None),
    ("/api/", "API endpoint", "PAST", None),
    ("/swagger-ui.html", "Swagger API hujjatlari", "O'RTA", r"swagger"),
    ("/api-docs", "API hujjatlari", "O'RTA", None),
    ("/graphql", "GraphQL endpoint", "O'RTA", None),
    ("/xmlrpc.php", "WordPress XML-RPC (brute-force uchun ishlatiladi)", "O'RTA", None),
    ("/robots.txt", "Qidiruv botlari qoidalari", "PAST", r"(?i)user-agent"),
    ("/sitemap.xml", "Sayt xaritasi", "PAST", r"<urlset|<sitemapindex"),
    ("/.well-known/security.txt", "Xavfsizlik bo'yicha aloqa (yaxshi amaliyot)", "PAST", r"(?i)contact:"),
    ("/crossdomain.xml", "Flash cross-domain siyosati", "PAST", r"cross-domain-policy"),
]


def module_files(t, opts):
    section(f"[6] SEZGIR FAYL VA KATALOGLAR  —  {t['host']}")
    if not t.get("base"):
        bad("Sayt HTTP/HTTPS orqali javob bermadi.")
        return
    base = t["base"].rstrip("/")
    rnd = "".join(random.choices(string.ascii_lowercase, k=14))
    st404, body404, _, _ = fetch(f"{base}/{rnd}.html")
    soft404 = st404 == 200
    if soft404:
        warn("Sayt mavjud bo'lmagan sahifalarga ham 200 qaytaradi (soft-404). "
             "Natijalar kontent bo'yicha tekshiriladi.")

    def check(item):
        path, desc, risk, rx = item
        st, body, _, final = fetch(base + path, max_body=200_000)
        exists = st == 200
        if exists and rx:
            exists = bool(re.search(rx, body, re.M))
        elif exists and soft404:
            exists = abs(len(body) - len(body404)) > 200
        if exists and urlparse(final).path.rstrip("/") != path.rstrip("/") and not rx:
            exists = False  # boshqa sahifaga yo'naltirildi
        return path, desc, risk, st, exists

    with ThreadPoolExecutor(max_workers=10) as ex:
        results = list(ex.map(check, SENSITIVE_PATHS))

    hits = 0
    for path, desc, risk, st, exists in results:
        if exists:
            if risk == "PAST":
                ok(f"{path:<26} {C.G}[{st}]{C.X} {desc}")
            else:
                hits += risk == "YUQORI"
                col = RISK_COL[risk]
                out(f"  {RISK_ICON[risk]} {path:<26} {col}[{st}] OCHIQ!{C.X} {desc}")
        elif st in (401, 403):
            info(f"{path:<26} {C.Y}[{st}]{C.X} mavjud, lekin himoyalangan")
        elif opts.verbose:
            out(f"  {C.D}    {path:<26} [{st}] yo'q{C.X}")
    out("")
    if hits:
        bad(f"{hits} ta YUQORI xavfli fayl/katalog ochiq! Darhol yoping yoki o'chiring.")
    else:
        ok("Yuqori xavfli ochiq fayl topilmadi.")


# ================================================================= [8] HISOBOT
def save_report(t, path=None):
    if not REPORT:
        warn("Hisobot bo'sh - avval biror skan bajaring.")
        return
    path = path or f"kawalski_{t['host']}_{datetime.datetime.now():%Y%m%d_%H%M}.txt"
    head = [ "=" * 70, f" KAWALSKI v{VERSION} HISOBOTI — {t['host']} ({t['ip']})",
             f" Sana: {datetime.datetime.now():%Y-%m-%d %H:%M}", "=" * 70]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(head + REPORT) + "\n")
    ok(f"Hisobot saqlandi: {C.BOLD}{os.path.abspath(path)}{C.X}")


# ================================================================= asosiy
def ask(prompt):
    try:
        return input(f"  {C.G}kawalski{C.X}{C.D}>{C.X} {prompt}").strip()
    except EOFError:
        return ""


def clean_host(raw):
    raw = raw.strip()
    if "://" not in raw:
        raw = "//" + raw
    return (urlparse(raw).hostname or "").lower()


def set_target(raw, assume_yes=False):
    host = clean_host(raw)
    if not host:
        bad("Noto'g'ri domen.")
        return None
    if not assume_yes:
        print(f"\n  {C.R}⚠  Ruxsatsiz skanerlash ko'p davlatlarda jinoyat hisoblanadi.{C.X}")
        a = ask(f"{host} ni skanerlashga ruxsatingiz bormi? (ha/yo'q): ").lower()
        if a not in ("ha", "h", "yes", "y"):
            warn("Bekor qilindi.")
            return None
    try:
        ip = socket.gethostbyname(host)
    except socket.gaierror:
        bad(f"Domen topilmadi (DNS xatosi): {host}")
        return None
    t = {"host": host, "ip": ip}
    port = urlparse(raw if "://" in raw else "//" + raw.strip()).port
    if port:
        t["web"] = f"{host}:{port}"  # masalan: example.com:8080
    info("Sayt tekshirilmoqda...")
    detect_base(t)
    t["cdn"] = detect_cdn(ip, t.get("headers"))
    REPORT.clear()
    return t


MODULES = {"1": module_ports, "2": module_structure, "3": module_dns,
           "4": module_ssl, "5": module_headers, "6": module_files}


def run_module(key, t, opts, interactive=True):
    if key == "1":
        module_ports(t, opts, interactive)
    elif key == "7":
        for k in ("3", "1", "4", "5", "2", "6"):
            if k == "1":
                module_ports(t, opts, interactive=False)
            else:
                MODULES[k](t, opts)
        save_report(t, opts.output)
    else:
        MODULES[key](t, opts)


def main():
    ap = argparse.ArgumentParser(prog="kawalski", description="Kawalski - veb-sayt xavfsizlik razvedkasi")
    ap.add_argument("target", nargs="?", help="domen yoki IP (masalan: example.com)")
    ap.add_argument("-m", "--module", choices=list("1234567"), help="menyusiz modulni ishga tushirish")
    ap.add_argument("-p", "--ports", help="'top', '1-1024', '80,443,8080' (standart: so'raladi)")
    ap.add_argument("--timeout", type=float, default=1.0, help="port timeout (soniya)")
    ap.add_argument("--threads", type=int, default=200, help="parallel oqimlar soni")
    ap.add_argument("--pages", type=int, default=80, help="crawl uchun maksimal sahifalar")
    ap.add_argument("-o", "--output", help="hisobot fayli nomi")
    ap.add_argument("-y", "--yes", action="store_true", help="ruxsat savolini o'tkazib yuborish")
    ap.add_argument("-v", "--verbose", action="store_true", help="topilmagan fayllarni ham ko'rsatish")
    ap.add_argument("--no-banner", action="store_true")
    opts = ap.parse_args()

    if not opts.no_banner:
        banner()

    # menyusiz rejim
    if opts.module:
        if not opts.target:
            ap.error("-m bilan target ko'rsatish shart")
        t = set_target(opts.target, opts.yes)
        if not t:
            sys.exit(1)
        target_box(t)
        if opts.module in "123456" and opts.ports is None:
            opts.ports = "top" if opts.module == "1" else None
        run_module(opts.module, t, opts, interactive=False)
        if opts.output and opts.module != "7":
            save_report(t, opts.output)
        return

    # interaktiv rejim
    t = None
    while not t:
        raw = opts.target or ask("Nishon domen yoki IP (masalan example.com): ")
        opts.target = None
        if not raw:
            continue
        t = set_target(raw, opts.yes)

    port_spec = opts.ports
    while True:
        print()
        target_box(t)
        show_menu()
        c = ask("Variantni tanlang: ")
        if c == "0":
            print(f"\n  {C.G}Xayr! Xavfsiz bo'ling.{C.X}\n")
            break
        if c == "8":
            save_report(t, opts.output)
        elif c == "9":
            new = set_target(ask("Yangi nishon: "), opts.yes)
            t = new or t
            continue
        elif c in MODULES or c == "7":
            opts.ports = port_spec
            run_module(c, t, opts)
        else:
            warn("Noto'g'ri tanlov.")
            continue
        ask(f"{C.D}Davom etish uchun Enter bosing...{C.X}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n\n  {C.Y}[!] To'xtatildi (Ctrl+C).{C.X}\n")
        sys.exit(130)
