# 📓 sketchbook-pptx

> Skill Claude untuk membuat presentasi PowerPoint bergaya **sketchbook educational** —
> estetika buku catatan yang hidup, bukan slide korporat.

![Style Preview](examples/media/preview.jpg)

---

## ✨ Tentang Skill Ini

Skill ini menghasilkan file `.pptx` dengan gaya visual **sketchbook educational**:

- 📄 Background kertas grid (graph paper) krem
- ✏️ Ilustrasi hand-drawn hitam-putih
- 🖊️ Tipografi bold humanis (Caveat, Nunito, Courier New)
- 🟡 Aksen warna stabilo (kuning, hijau neon, merah, biru teal)
- 🎮 Ornamen pixel-art dan sparkle
- 📐 Layout asimetris yang bervariasi tiap slide

---

## 🗂️ Struktur Folder

```
sketchbook-pptx/
├── SKILL.md                  ← Pintu masuk skill (dibaca Claude pertama)
├── docs/
│   ├── editing.md            ← Workflow edit XML slide step-by-step
│   ├── design.md             ← Design taste, palet, layout, avoid list
│   └── qa.md                 ← QA checklist & verifikasi output
├── scripts/
│   ├── office/
│   │   ├── unpack.py         ← Ekstrak PPTX → folder XML
│   │   ├── pack.py           ← Repack folder XML → PPTX
│   │   └── soffice.py        ← Konversi PPTX → PDF via LibreOffice
│   ├── add_slide.py          ← Duplikasi slide ke posisi tertentu
│   ├── clean.py              ← Bersihkan file orphan
│   └── thumbnail.py          ← Render preview grid semua slide
└── examples/
    ├── input.pptx            ← Template referensi kosong
    ├── output-ref.pptx       ← Contoh output yang sudah benar
    └── media/                ← Aset gambar, ikon, ornamen
```

---

## ⚙️ Instalasi

### 1. Clone / download skill ini

```bash
# Clone repo
git clone https://github.com/samuelumban/sketchbook-pptx.git

# Atau download ZIP dan ekstrak ke folder skills Claude kamu
```

### 2. Install Python dependencies

```bash
pip install python-pptx pillow lxml pdf2image
```

### 3. Install LibreOffice

LibreOffice diperlukan untuk konversi PPTX → PDF dan render thumbnail.

```bash
# Ubuntu / Debian
sudo apt install libreoffice poppler-utils

# macOS
brew install --cask libreoffice
brew install poppler

# Windows
# Download dari https://www.libreoffice.org/download/
```

### 4. Verifikasi instalasi

```bash
# Cek LibreOffice
python scripts/office/soffice.py --check

# Test unpack + pack
python scripts/office/unpack.py examples/input.pptx test_unpacked/ --clean
python scripts/office/pack.py test_unpacked/ test_output.pptx --original examples/input.pptx --overwrite
python scripts/thumbnail.py test_output.pptx --grid
```

---

## 🚀 Cara Pakai

### Membuat presentasi baru dari nol

Berikan prompt ke Claude:

```
Buatkan presentasi sketchbook educational tentang [topik].
Gunakan skill sketchbook-pptx.
Jumlah slide: [N].
Audience: [pelajar SMA / mahasiswa / guru].
```

### Mengedit presentasi yang sudah ada

```
Edit file presentasi ini: [upload file .pptx]
Ubah slide 3 menjadi layout callout-box.
Tambahkan slide baru tentang [subtopik] setelah slide 5.
```

### Contoh prompt lengkap

```
Buatkan presentasi sketchbook educational tentang "Fotosintesis" untuk pelajar SMA.
- 8 slide
- Slide 1: title-hero dengan judul besar
- Slide 2-6: penjelasan tahap fotosintesis (layout 2-col-sketch)
- Slide 7: fakta menarik (layout callout-box)
- Slide 8: rangkuman + CTA (layout checklist)
Gunakan skill sketchbook-pptx.
```

---

## 🎨 Design System

### Palet Warna

| Peran | Hex | Preview |
|---|---|---|
| Background krem | `#FEFAE0` | 🟨 |
| Teks utama | `#1A1A1A` | ⬛ |
| Kuning stabilo | `#FFD60A` | 🟡 |
| Hijau neon | `#70E000` | 🟢 |
| Merah pixel | `#FF4D4F` | 🔴 |
| Biru teal | `#00C9FF` | 🔵 |
| Navy divider | `#1B1F3B` | 🌑 |

### Font Stack

| Peran | Font |
|---|---|
| Judul hero | Caveat Bold |
| Heading | Nunito Bold |
| Body | Nunito Regular |
| Sub-judul typewriter | Courier New |
| Caption | Nunito Light |

### Layout Tersedia

| ID | Deskripsi |
|---|---|
| `title-hero` | Judul besar + ilustrasi, slide pembuka |
| `2-col-sketch` | Visual kiri, teks kanan |
| `callout-box` | Satu fakta/definisi utama dalam kotak stabilo |
| `grid-2x2` | Perbandingan 4 poin |
| `quote-big` | Kutipan atau pesan emosional |
| `checklist` | Rangkuman + CTA |
| `section-divider` | Pemisah bagian, background navy |

Detail lengkap → [`docs/design.md`](docs/design.md)

---

## 🛠️ Scripts Reference

### `unpack.py` — Ekstrak PPTX ke XML

```bash
python scripts/office/unpack.py input.pptx unpacked/
python scripts/office/unpack.py input.pptx unpacked/ --clean --verbose
```

### `pack.py` — Repack XML ke PPTX

```bash
# Dengan original sebagai base (direkomendasikan)
python scripts/office/pack.py unpacked/ output.pptx --original input.pptx

# Dari nol
python scripts/office/pack.py unpacked/ output.pptx --overwrite
```

### `soffice.py` — Konversi ke PDF

```bash
python scripts/office/soffice.py output.pptx output.pdf
python scripts/office/soffice.py output.pptx output.pdf --timeout 120
python scripts/office/soffice.py --check   # cek instalasi
```

### `add_slide.py` — Tambah Slide

```bash
# Duplikasi slide 1 ke posisi 3
python scripts/add_slide.py unpacked/ --source 1 --position 3

# Duplikasi slide 2 ke akhir
python scripts/add_slide.py unpacked/ --source 2 --position end

# Buat 3 duplikat sekaligus
python scripts/add_slide.py unpacked/ --source 1 --position end --count 3
```

### `clean.py` — Bersihkan Orphan

```bash
# Cek dulu (aman)
python scripts/clean.py unpacked/ --dry-run

# Bersihkan
python scripts/clean.py unpacked/
python scripts/clean.py unpacked/ --verbose
```

### `thumbnail.py` — Preview Slide

```bash
# Render semua slide ke thumbnails/
python scripts/thumbnail.py output.pptx

# Render + buat grid overview
python scripts/thumbnail.py output.pptx --grid

# Ke folder custom, resolusi tinggi
python scripts/thumbnail.py output.pptx --output qa_output/ --dpi 200
```

---

## 📋 Workflow Lengkap (Manual)

```bash
# 1. Ekstrak template
python scripts/office/unpack.py examples/input.pptx unpacked/ --clean

# 2. Edit slide (manual atau via Claude)
# Edit file di unpacked/ppt/slides/slideN.xml

# 3. Tambah slide baru jika perlu
python scripts/add_slide.py unpacked/ --source 1 --position end

# 4. Bersihkan orphan
python scripts/clean.py unpacked/ --dry-run   # cek dulu
python scripts/clean.py unpacked/              # bersihkan

# 5. Pack ke PPTX
python scripts/office/pack.py unpacked/ output.pptx --original examples/input.pptx --overwrite

# 6. QA visual
python scripts/thumbnail.py output.pptx --grid --output qa_output/slide_grid.jpg

# 7. Deliver
# present_files output.pptx
```

---

## 🔍 Troubleshooting

| Error | Solusi |
|---|---|
| `LibreOffice tidak ditemukan` | `sudo apt install libreoffice` |
| `pdf2image ImportError` | `pip install pdf2image pillow` |
| PPTX tidak bisa dibuka | Jalankan `clean.py` lalu `pack.py` ulang |
| Font tidak tampil | Pastikan Caveat/Nunito terinstall di sistem |
| Slide kosong setelah pack | Cek `presentation.xml` — slide harus terdaftar di `sldIdLst` |
| Teks overflow | Perbesar bounding box atau kecilkan `sz` di XML |
| Warna tidak muncul | Hex tanpa `#`: gunakan `val="FFD60A"` bukan `val="#FFD60A"` |

---

## 📚 Dokumentasi Lengkap

| File | Isi |
|---|---|
| [`SKILL.md`](SKILL.md) | Trigger, workflow, constraints ringkas |
| [`docs/editing.md`](docs/editing.md) | XML editing guide, EMU calculator, snippet siap pakai |
| [`docs/design.md`](docs/design.md) | Palet warna, tipografi, layout wireframe, avoid list |
| [`docs/qa.md`](docs/qa.md) | QA scripts, checklist per step, kriteria lulus/gagal |

---

## 📄 Lisensi

MIT License — bebas digunakan dan dimodifikasi.

---

*Dibuat untuk ekosistem Claude Skills · Gaya: Sketchbook Educational*
