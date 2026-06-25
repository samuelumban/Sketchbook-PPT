# editing.md — Workflow Edit XML Slide

Panduan ini dibaca Claude **sebelum menyentuh file apapun**. Ikuti urutan ini tanpa skip.

---

## Prasyarat

```bash
# Pastikan tersedia:
python3 --version          # >= 3.8
libreoffice --version      # untuk konversi PDF
pip install python-pptx pillow lxml
```

---

## FASE 1 — READ (Pahami Konten & Konteks)

### 1.1 Baca brief pengguna
Identifikasi dari permintaan:
- **Topik** slide (apa yang akan dijelaskan?)
- **Jumlah slide** yang diminta
- **Audience** (pelajar? guru? umum?)
- **Ada file input?** (template yang harus diikuti atau dibuat dari nol)

### 1.2 Jika ada file input — ekstrak teks dulu
```bash
# Baca teks tanpa unpack (cepat, untuk orientasi)
python3 -c "
from pptx import Presentation
prs = Presentation('input.pptx')
for i, slide in enumerate(prs.slides):
    print(f'--- Slide {i+1} ---')
    for shape in slide.shapes:
        if shape.has_text_frame:
            print(shape.text_frame.text)
"
```

### 1.3 Lihat thumbnail visual
```bash
python scripts/thumbnail.py input.pptx
# Output: thumbnails/slide_grid.jpg
# Buka dan perhatikan: layout apa yang sudah ada, mana yang perlu diubah
```

---

## FASE 2 — UNPACK (Ekstrak ke XML)

```bash
python scripts/office/unpack.py input.pptx unpacked/
```

Struktur folder hasil unpack:
```
unpacked/
├── ppt/
│   ├── slides/
│   │   ├── slide1.xml      ← konten slide 1
│   │   ├── slide2.xml      ← konten slide 2
│   │   └── _rels/          ← relasi antar file
│   ├── slideLayouts/       ← layout master
│   ├── slideMasters/       ← master template
│   ├── theme/              ← tema warna & font
│   └── media/              ← gambar & aset embed
├── [Content_Types].xml
└── _rels/
```

> **Jangan edit** file di `slideMasters/` atau `slideLayouts/` kecuali sangat perlu.
> Semua edit konten dilakukan di `ppt/slides/slideN.xml`.

---

## FASE 3 — EDIT (Ubah Konten di XML)

### 3.1 Struktur dasar slideN.xml

```xml
<p:sld>
  <p:cSld>
    <p:spTree>
      <!-- Shape 1: Background rectangle -->
      <p:sp> ... </p:sp>
      <!-- Shape 2: Judul -->
      <p:sp> ... </p:sp>
      <!-- Shape 3: Body teks -->
      <p:sp> ... </p:sp>
      <!-- Shape 4: Gambar/ikon -->
      <p:pic> ... </p:pic>
    </p:spTree>
  </p:cSld>
</p:sld>
```

### 3.2 Edit teks dalam shape

```xml
<p:sp>
  <p:nvSpPr>
    <p:cNvPr id="2" name="Title 1"/>
    <p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>
    <p:nvPr><p:ph type="title"/></p:nvPr>
  </p:nvSpPr>
  <p:spPr/>
  <p:txBody>
    <a:bodyPr/>
    <a:lstStyle/>
    <a:p>
      <a:r>
        <a:rPr lang="id-ID" sz="4400" b="1" dirty="0">
          <!-- sz dalam 1/100 pt: 4400 = 44pt -->
        </a:rPr>
        <a:t>Judul Slide Di Sini</a:t>
      </a:r>
    </a:p>
  </p:txBody>
</p:sp>
```

### 3.3 Ukuran font (sz) — referensi cepat

| Level | sz value | Setara pt | Dipakai untuk |
|---|---|---|---|
| Display/Hero | `5200` | 52pt | Judul slide pembuka |
| H1 | `4000–4400` | 40–44pt | Judul slide biasa |
| H2 | `2800–3200` | 28–32pt | Sub-heading |
| Body | `1600–1800` | 16–18pt | Teks penjelasan |
| Caption | `1000–1200` | 10–12pt | Label kecil, sumber |

### 3.4 Warna teks (solidFill)

```xml
<a:rPr>
  <a:solidFill>
    <a:srgbClr val="1A1A1A"/>  <!-- hitam utama -->
  </a:solidFill>
</a:rPr>
```

Palet warna yang boleh dipakai:
```
#1A1A1A  — teks utama (hampir hitam)
#4A4A4A  — teks sekunder (abu gelap)
#FEFAE0  — background krem kertas
#FFD60A  — kuning highlighter
#70E000  — hijau neon
#FF4D4F  — merah aksen
#00C9FF  — biru teal muda
#FFFFFF  — putih bersih
```

### 3.5 Highlight / background teks (seperti stabilo)

```xml
<!-- Kotak highlight di belakang teks -->
<p:sp>
  <p:spPr>
    <a:xfrm>
      <a:off x="457200" y="685800"/>   <!-- posisi dalam EMU -->
      <a:ext cx="2743200" cy="457200"/> <!-- ukuran -->
    </a:xfrm>
    <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
    <a:solidFill>
      <a:srgbClr val="FFD60A"/>  <!-- kuning stabilo -->
    </a:solidFill>
    <a:ln><a:noFill/></a:ln>
  </p:spPr>
</p:sp>
```

> **Penting:** Shape highlight harus ditempatkan **sebelum** shape teks di XML supaya teks muncul di atas.

### 3.6 Konversi ukuran — EMU Calculator

```
1 inci  = 914400 EMU
1 cm    = 360000 EMU
1 pt    = 12700  EMU

Slide standar 16:9:
  Lebar  = 9144000 EMU  (10 inci)
  Tinggi = 5143500 EMU  (5.625 inci)

Margin aman (0.5 inci dari tepi):
  Kiri/kanan: mulai dari x=457200, max cx hingga 8229600
  Atas/bawah: mulai dari y=457200, max cy hingga 4229100
```

### 3.7 Bullet list dengan karakter custom

```xml
<a:p>
  <a:pPr marL="342900" indent="-342900">
    <a:buFont typeface="Arial"/>
    <a:buChar char="→"/>   <!-- gunakan ini, bukan bullet unicode langsung -->
  </a:pPr>
  <a:r>
    <a:rPr sz="1800"/>
    <a:t>Item pertama di sini</a:t>
  </a:r>
</a:p>
```

### 3.8 Tambah slide baru dari template

```bash
python scripts/add_slide.py unpacked/ --source 1 --position 3
# Menduplikasi slide 1 ke posisi 3
# Lalu edit unpacked/ppt/slides/slide3.xml untuk konten baru
```

### 3.9 Font sketchbook — cara set di XML

```xml
<a:rPr>
  <a:latin typeface="Caveat" panose="020B0604020202020204" 
           pitchFamily="34" charset="0"/>
</a:rPr>

<!-- Atau untuk sub-judul typewriter: -->
<a:rPr>
  <a:latin typeface="Courier New"/>
</a:rPr>
```

---

## FASE 4 — CLEAN (Bersihkan Orphan)

Setelah semua edit selesai, wajib jalankan:

```bash
python scripts/clean.py unpacked/
```

Script ini menghapus:
- File media di `ppt/media/` yang tidak direferensikan slide manapun
- Relasi `.rels` yang mengarah ke file tidak ada
- Entri di `[Content_Types].xml` yang orphan

> Jangan skip langkah ini — orphan file menyebabkan PPTX corrupt saat dibuka di PowerPoint.

---

## FASE 5 — PACK (Repack ke PPTX)

```bash
python scripts/office/pack.py unpacked/ output.pptx --original input.pptx
```

Flag `--original` penting: memastikan binary part (font embed, custom properties)
dari file asli tidak hilang saat repack.

Jika membuat dari nol (tidak ada input):
```bash
python scripts/office/pack.py unpacked/ output.pptx
```

---

## FASE 6 — QA VISUAL

```bash
# Konversi ke PDF dulu
python scripts/office/soffice.py output.pptx output.pdf

# Render tiap halaman PDF ke JPEG untuk inspeksi
python scripts/thumbnail.py output.pptx --output qa_thumbnails/
```

Lakukan checklist dari **`docs/qa.md`** — jangan deliver sebelum semua item ✅.

---

## FASE 7 — DELIVER

```bash
# Pastikan file final ada di lokasi yang benar
ls -lh output.pptx
```

Kemudian panggil `present_files` dengan path output.pptx.
Sertakan ringkasan singkat: jumlah slide, layout yang dipakai, font yang digunakan.

---

## Troubleshooting Umum

| Error | Penyebab | Solusi |
|---|---|---|
| PPTX tidak bisa dibuka | XML malformed | Validasi XML dengan `xmllint --noout slideN.xml` |
| Font tidak tampil benar | Font tidak terinstall di LibreOffice | Ganti ke font safe list di SKILL.md |
| Gambar hilang | Relasi `.rels` tidak diupdate | Jalankan ulang `clean.py` |
| Teks overflow | `sz` terlalu besar atau `cx` terlalu kecil | Kurangi sz atau perbesar bounding box |
| Warna tidak muncul | Val hex salah format | Pastikan tanpa `#`, 6 karakter: `val="FFD60A"` |
| Slide kosong setelah pack | `add_slide.py` tidak update `presentation.xml` | Cek `ppt/presentation.xml` — pastikan slide terdaftar di `<p:sldIdLst>` |
