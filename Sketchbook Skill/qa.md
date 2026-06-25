# qa.md — QA Checklist & Verifikasi Output

Dokumen ini dijalankan Claude di **FASE 6** setelah pack selesai.
Jangan deliver file apapun sebelum semua section di bawah ini lulus ✅.

---

## Setup QA Environment

```bash
# Pastikan semua dependency tersedia
pip install python-pptx pillow pdf2image --quiet
libreoffice --version  # harus muncul, bukan error

# Buat folder kerja QA
mkdir -p qa_output/thumbnails
```

---

## STEP 1 — Render Visual (wajib dilakukan pertama)

### 1a. Konversi PPTX ke PDF
```bash
python scripts/office/soffice.py output.pptx qa_output/output.pdf

# Verifikasi PDF terbentuk
ls -lh qa_output/output.pdf
# Expected: file ada, ukuran > 50KB
```

### 1b. Render tiap slide ke JPEG
```bash
python scripts/thumbnail.py output.pptx --output qa_output/thumbnails/

# Verifikasi semua slide ter-render
ls qa_output/thumbnails/
# Expected: slide_01.jpg, slide_02.jpg, ... sesuai jumlah slide
```

### 1c. Buat grid overview semua slide
```bash
python scripts/thumbnail.py output.pptx --grid --output qa_output/slide_grid.jpg

# Buka dan inspeksi grid ini untuk QA visual cepat
```

> Jika render gagal (PDF kosong atau JPEG error) → **STOP, jangan lanjut**.
> Kembali ke FASE 3 dan periksa XML yang corrupt.

---

## STEP 2 — QA Konten (per slide)

Jalankan script berikut untuk ekstrak teks semua slide:

```bash
python3 -c "
from pptx import Presentation
prs = Presentation('output.pptx')
print(f'Total slide: {len(prs.slides)}')
print('='*50)
for i, slide in enumerate(prs.slides):
    print(f'\n--- SLIDE {i+1} ---')
    for shape in slide.shapes:
        if shape.has_text_frame:
            for para in shape.text_frame.paragraphs:
                text = para.text.strip()
                if text:
                    print(f'  [{shape.name}] {text[:80]}')
" 2>&1 | tee qa_output/content_check.txt
```

### Checklist Konten

Untuk setiap slide, verifikasi:

- [ ] **Teks tidak terpotong** — tidak ada kalimat yang berakhir tiba-tiba di tengah
- [ ] **Tidak ada placeholder** — tidak ada teks `[PLACEHOLDER]`, `Lorem ipsum`, `Slide X`
- [ ] **Bahasa konsisten** — jika slide dalam Bahasa Indonesia, semua slide Indonesia
- [ ] **Judul unik** — tidak ada 2 slide dengan judul identik (kecuali intentional)
- [ ] **Urutan logis** — alur dari pembuka → isi → penutup masuk akal

---

## STEP 3 — QA Visual (inspeksi thumbnail)

Buka `qa_output/slide_grid.jpg` dan periksa tiap slide secara visual.

### 3a. Checklist Background

```bash
# Deteksi slide dengan background putih polos (bukan krem)
python3 -c "
from PIL import Image
import os, glob

thumbnails = sorted(glob.glob('qa_output/thumbnails/slide_*.jpg'))
for path in thumbnails:
    img = Image.open(path)
    # Sample pixel pojok kiri atas (area background)
    pixel = img.getpixel((10, 10))
    r, g, b = pixel[:3]
    # #FFFFFF = putih polos (perlu dicek)
    if r > 250 and g > 250 and b > 250:
        print(f'⚠️  {os.path.basename(path)}: Background kemungkinan putih polos — cek grid')
    else:
        print(f'✅ {os.path.basename(path)}: Background OK (r={r}, g={g}, b={b})')
"
```

Expected output: semua `✅` atau `⚠️` hanya di section divider (navy).

### 3b. Checklist Layout Variety

Tandai layout tiap slide secara manual dari thumbnail:

| Slide | Layout | Visual Element | Aksen Warna |
|---|---|---|---|
| 1 | title-hero | ✅/❌ | ✅/❌ |
| 2 | 2-col-sketch | ✅/❌ | ✅/❌ |
| ... | ... | ... | ... |

- [ ] **Tidak ada 2 slide berturut-turut** dengan layout identik
- [ ] **Setiap slide punya elemen visual** — bukan hanya teks di atas background

### 3c. Checklist Overflow Teks

```bash
# Deteksi shape dengan teks yang kemungkinan overflow
python3 -c "
from pptx import Presentation
from pptx.util import Emu

prs = Presentation('output.pptx')
slide_w = prs.slide_width
slide_h = prs.slide_height

issues = []
for i, slide in enumerate(prs.slides):
    for shape in slide.shapes:
        if not shape.has_text_frame:
            continue
        # Cek apakah shape melewati batas slide
        right_edge = shape.left + shape.width
        bottom_edge = shape.top + shape.height
        margin = 457200  # 0.5 inci dalam EMU
        
        if shape.left < margin:
            issues.append(f'Slide {i+1} [{shape.name}]: Terlalu kiri ({shape.left} EMU)')
        if shape.top < margin:
            issues.append(f'Slide {i+1} [{shape.name}]: Terlalu atas ({shape.top} EMU)')
        if right_edge > slide_w - margin:
            issues.append(f'Slide {i+1} [{shape.name}]: Terlalu kanan (right={right_edge} EMU)')
        if bottom_edge > slide_h - margin:
            issues.append(f'Slide {i+1} [{shape.name}]: Terlalu bawah (bottom={bottom_edge} EMU)')

if issues:
    print('⚠️  OVERFLOW TERDETEKSI:')
    for issue in issues:
        print(f'  - {issue}')
else:
    print('✅ Semua shape dalam batas margin aman')
" 2>&1 | tee qa_output/overflow_check.txt
```

**Aturan:** Output harus `✅ Semua shape dalam batas margin aman`.
Jika ada `⚠️` → kembali ke editing, perbesar bounding box atau kecilkan font.

---

## STEP 4 — QA Font

```bash
# Daftar semua font yang dipakai di file
python3 -c "
from pptx import Presentation
from pptx.util import Pt

prs = Presentation('output.pptx')
fonts_used = set()

for slide in prs.slides:
    for shape in slide.shapes:
        if shape.has_text_frame:
            for para in shape.text_frame.paragraphs:
                for run in para.runs:
                    if run.font.name:
                        fonts_used.add(run.font.name)

SAFE_FONTS = {
    'Caveat', 'Patrick Hand', 'Nunito', 'Calibri', 'Arial',
    'Courier New', 'Lucida Console', 'Times New Roman'
}
BANNED_FONTS = {'Aptos', 'Segoe UI', 'Calibri Light'}

print('Font yang digunakan:')
for font in sorted(fonts_used):
    if font in BANNED_FONTS:
        print(f'  ❌ BANNED: {font} — ganti ke safe list!')
    elif font in SAFE_FONTS:
        print(f'  ✅ {font}')
    else:
        print(f'  ⚠️  {font} — tidak di safe list, cek apakah tersedia di LibreOffice')
" 2>&1 | tee qa_output/font_check.txt
```

**Aturan:** Tidak boleh ada `❌ BANNED`. `⚠️` boleh jika font tersedia di target environment.

---

## STEP 5 — QA Warna Aksen

```bash
# Cek jumlah warna aksen yang dipakai per slide
python3 -c "
from pptx import Presentation
from pptx.dml.color import RGBColor

ACCENT_COLORS = {
    'FFD60A': 'Kuning stabilo',
    '70E000': 'Hijau neon',
    'FF4D4F': 'Merah pixel',
    '00C9FF': 'Biru teal',
}

prs = Presentation('output.pptx')
for i, slide in enumerate(prs.slides):
    accents_found = set()
    for shape in slide.shapes:
        if shape.has_text_frame:
            for para in shape.text_frame.paragraphs:
                for run in para.runs:
                    if run.font.color and run.font.color.type:
                        try:
                            hex_color = str(run.font.color.rgb).upper()
                            if hex_color in ACCENT_COLORS:
                                accents_found.add(hex_color)
                        except:
                            pass
    
    count = len(accents_found)
    names = [ACCENT_COLORS[c] for c in accents_found]
    if count > 2:
        print(f'⚠️  Slide {i+1}: {count} aksen ({\", \".join(names)}) — max 2 per slide')
    else:
        print(f'✅ Slide {i+1}: {count} aksen — OK')
" 2>&1 | tee qa_output/color_check.txt
```

---

## STEP 6 — QA File Integrity

```bash
# Cek apakah PPTX valid dan bisa dibuka
python3 -c "
from pptx import Presentation
import sys

try:
    prs = Presentation('output.pptx')
    n = len(prs.slides)
    w = prs.slide_width.inches
    h = prs.slide_height.inches
    print(f'✅ File valid: {n} slide, {w:.2f}\" x {h:.2f}\"')
    
    # Cek rasio 16:9
    ratio = w / h
    if abs(ratio - 16/9) < 0.01:
        print(f'✅ Rasio slide: 16:9 (benar)')
    else:
        print(f'⚠️  Rasio slide: {ratio:.3f} (bukan 16:9 — cek ukuran slide)')
except Exception as e:
    print(f'❌ File corrupt: {e}')
    sys.exit(1)
" 2>&1 | tee qa_output/integrity_check.txt

# Cek ukuran file (terlalu kecil = kemungkinan rusak)
python3 -c "
import os
size = os.path.getsize('output.pptx')
size_kb = size / 1024
print(f'Ukuran file: {size_kb:.1f} KB')
if size_kb < 20:
    print('⚠️  File sangat kecil — kemungkinan konten hilang')
elif size_kb > 50000:
    print('⚠️  File sangat besar (>50MB) — media mungkin tidak dioptimasi')
else:
    print('✅ Ukuran file normal')
"
```

---

## STEP 7 — QA Final Scorecard

Jalankan setelah semua step di atas selesai:

```bash
echo "=== QA FINAL SCORECARD ===" > qa_output/scorecard.txt
echo "" >> qa_output/scorecard.txt

grep -c "✅" qa_output/content_check.txt 2>/dev/null && echo "Content check: DONE" >> qa_output/scorecard.txt
grep -c "✅" qa_output/overflow_check.txt 2>/dev/null && echo "Overflow check: DONE" >> qa_output/scorecard.txt  
grep -c "✅" qa_output/font_check.txt 2>/dev/null && echo "Font check: DONE" >> qa_output/scorecard.txt
grep -c "✅" qa_output/color_check.txt 2>/dev/null && echo "Color check: DONE" >> qa_output/scorecard.txt
grep -c "✅" qa_output/integrity_check.txt 2>/dev/null && echo "Integrity check: DONE" >> qa_output/scorecard.txt

cat qa_output/scorecard.txt
```

---

## Kriteria LULUS / GAGAL

| Check | Lulus jika | Gagal jika |
|---|---|---|
| **Render** | PDF & JPEG terbentuk, ukuran wajar | File kosong, error LibreOffice |
| **Konten** | Tidak ada placeholder, teks utuh | Ada `Lorem ipsum`, teks terpotong |
| **Overflow** | Semua shape dalam margin 0.5 inci | Ada shape keluar batas slide |
| **Font** | Tidak ada font BANNED | Ada `Aptos` atau font tidak dikenal |
| **Warna** | Max 2 aksen per slide | Lebih dari 2 aksen dalam 1 slide |
| **Integrity** | File valid, rasio 16:9 | File corrupt, rasio salah |
| **Visual variety** | Layout berbeda tiap slide | 2+ slide berturut layout sama |

### Keputusan Deliver

```
Semua ✅  →  Lanjut present_files output.pptx
Ada ⚠️   →  Nilai risiko: ringan boleh deliver + catatan, berat harus perbaiki
Ada ❌   →  WAJIB perbaiki sebelum deliver — kembali ke FASE 3
```

---

## Template Pesan Deliver ke User

Setelah lulus QA, sertakan ringkasan ini saat deliver:

```
✅ File siap: output.pptx
📊 Total slide: [N] slide
🎨 Layout dipakai: [list layout, e.g. title-hero, 2-col-sketch, callout-box]
🔤 Font: [list font]
⚠️  Catatan: [jika ada ⚠️ dari QA — jelaskan singkat]
```
