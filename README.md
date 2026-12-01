# Kawalski

Veb-sayt xavfsizlik razvedkasi uchun terminal tool. Hisobot o'zbek tilida chiqadi.
Kali Linux, Ubuntu, macOS va Windows'da ishlaydi. Faqat Python 3.9+ kerak.

> ⚠️ **Ogohlantirish:** Kawalski'ni faqat o'zingizga tegishli yoki egasidan **yozma ruxsat** olgan tizimlarda ishlating. Ruxsatsiz skanerlash qonunga zid.

## Imkoniyatlar

| # | Modul | Nima qiladi |
|---|-------|-------------|
| 1 | Port skaner | Ochiq portlarni topadi. Har bir port uchun vazifasini, nega ochiq ekanini, xavf darajasini va tavsiyani ko'rsatadi |
| 2 | Sayt strukturasi | Saytni aylanib chiqadi (sitemap.xml ham), sahifalarni daraxt (tree) shaklida chizadi. Formalar va sezgir sahifalarni belgilaydi |
| 3 | DNS / IP / CDN | A/AAAA yozuvlari, reverse DNS, NS/MX/TXT, SPF/DMARC, Cloudflare va boshqa CDN'larni aniqlaydi |
| 4 | SSL/TLS | Sertifikat egasi, muddati, TLS versiyasi, eskirgan TLS 1.0/1.1 |
| 5 | HTTP sarlavhalar | Xavfsizlik header'lari (baho bilan), versiya oshkor bo'lishi, cookie flag'lari, texnologiyalar (WordPress, Laravel, React...) |
| 6 | Sezgir fayllar | `.git`, `.env`, backup, SQL dump, phpinfo, admin panellar |
| 7 | To'liq skan | Hammasini ketma-ket bajaradi va hisobotni saqlaydi |

## O'rnatish

```bash
git clone https://github.com/777shoxx/kawalski.git
cd kawalski
pip install -r requirements.txt   # ixtiyoriy: NS/MX/SPF/DMARC uchun
```

## Ishlatish

```bash
python3 kawalski.py                       # interaktiv menyu
python3 kawalski.py example.com           # nishon bilan menyu
python3 kawalski.py example.com -m 1 -p 1-1024
python3 kawalski.py example.com -m 2 --pages 150
python3 kawalski.py example.com -m 7 -o hisobot.txt
```

| Parametr | Tavsif |
|----------|--------|
| `-m, --module` | Menyusiz modulni ishga tushirish (1-7) |
| `-p, --ports` | `top`, `1-1024`, `1-65535`, `80,443,8000-8100` |
| `--threads` | Parallel oqimlar (standart 200) |
| `--timeout` | Port timeout soniyada (standart 1.0) |
| `--pages` | Crawl uchun maksimal sahifa (standart 80) |
| `-o, --output` | Hisobot fayli |
| `-y, --yes` | Ruxsat savolini o'tkazib yuborish |
| `-v, --verbose` | Topilmagan fayllarni ham ko'rsatish |

## Litsenziya

MIT
