---
name: sketchbook-pptx
description: >
  Buat presentasi PowerPoint (.pptx) bergaya sketchbook educational — latar kertas krem/putih bertekstur,
  ilustrasi hand-drawn hitam-putih, tipografi bold humanis, aksen warna kuning stabilo + merah + hijau neon
  layaknya catatan kuliah yang hidup. Gunakan skill ini SETIAP KALI pengguna meminta:
  presentasi bergaya sketchbook, slide catatan belajar, educational deck, "slide kayak buku sketsa",
  "slide hand-drawn", "slide seperti contoh arsitektur", atau kapan pun file .pptx / .potx
  disebutkan sebagai input atau output. Juga aktif untuk: "buatkan presentasi", "buat slide",
  "deck presentasi", "PowerPoint", "edit pptx", atau membaca/mengekstrak isi file presentasi.
---

# Sketchbook Educational PPTX Skill

Skill ini menghasilkan file `.pptx` bergaya **sketchbook educational** — estetika buku catatan yang
hidup, bukan slide korporat. Setiap slide terasa seperti halaman dari buku sketsa seorang guru kreatif:
ada coretan, highlighter, ikon ilustratif, dan layout yang tidak monoton.

---

## Kapan gunakan skill ini

**Gunakan** jika ada:
- File `.pptx` atau `.potx` disebutkan (input maupun output)
- Kata: "slide", "presentasi", "deck", "PowerPoint", "pptx"
- Permintaan membuat, mengedit, membaca, atau mengekstrak konten presentasi
- Gaya visual: "sketchbook", "hand-drawn", "educational", "catatan belajar", "buku sketsa"

**Jangan gunakan** untuk:
- File PDF, Word, atau Excel tanpa kaitan presentasi
- Ringkasan teks murni tanpa perlu menghasilkan file

---

## Workflow Wajib (urut, jangan dilewati)

```
1. READ      → Baca SKILL.md ini + docs/design.md untuk internalisasi gaya
2. ANALYZE   → Jalankan thumbnail.py jika ada file input; identifikasi struktur konten
3. UNPACK    → python scripts/office/unpack.py input.pptx unpacked/
4. EDIT      → Edit tiap unpacked/ppt/slides/slideN.xml sesuai docs/editing.md
5. CLEAN     → python scripts/clean.py unpacked/
6. PACK      → python scripts/office/pack.py unpacked/ output.pptx --original input.pptx
7. QA        → Render PDF/JPEG, lakukan checklist dari docs/qa.md
8. DELIVER   → present_files output.pptx
```

> Untuk detail tiap langkah → baca **`docs/editing.md`**
> Untuk aturan visual → baca **`docs/design.md`**
> Untuk verifikasi output → baca **`docs/qa.md`**

---

## Struktur Folder Skill

```
sketchbook-pptx/
├── SKILL.md                  ← file ini
├── docs/
│   ├── editing.md            ← workflow edit XML slide step-by-step
│   ├── design.md             ← taste, palet, layout, tipografi, avoid list
│   └── qa.md                 ← checklist verifikasi visual & konten
├── scripts/
│   ├── office/
│   │   ├── unpack.py         ← ekstrak PPTX → folder XML
│   │   ├── pack.py           ← repack folder XML → PPTX
│   │   └── soffice.py        ← konversi ke PDF via LibreOffice
│   ├── add_slide.py          ← duplikasi slide dari template
│   ├── clean.py              ← bersihkan file orphan
│   └── thumbnail.py          ← preview grid semua slide
└── examples/
    ├── input.pptx            ← template referensi kosong
    ├── output-ref.pptx       ← contoh output yang sudah benar
    └── media/                ← aset gambar & ikon yang boleh dipakai
```

---

## Constraints Kritis (wajib dipatuhi)

| Rule | Detail |
|---|---|
| **Font body** | Hanya: `Caveat`, `Patrick Hand`, `Nunito`, `Calibri`, `Arial` |
| **Font display** | `Caveat Bold` atau `Patrick Hand` untuk judul bergaya handwritten |
| **Jangan pakai** | `Aptos` — tidak tersedia di LibreOffice |
| **Margin minimum** | 0.5 inci dari semua sisi slide |
| **Overflow teks** | Teks di luar bounding box = **bug wajib diperbaiki** sebelum deliver |
| **Bullet unicode** | Jangan `•` langsung — gunakan `<a:buChar char="•"/>` di XML |
| **Background** | Jangan polos putih #FFFFFF — gunakan tekstur krem atau motif grid |
| **Tiap slide** | Wajib ada minimal 1 elemen visual (ikon, shape, ilustrasi, atau callout) |

---

## Identitas Visual Singkat

> **Gaya:** Sketchbook educational — seperti catatan kuliah yang ditulis ulang dengan rapi oleh
> mahasiswa kreatif. Ada grid kertas, coretan pensil, highlighter neon, ikon outline sederhana.

- **Dominan:** Krem kertas `#FEFAE0` atau putih `#FFFFFF` (60%)
- **Struktur:** Hitam/abu `#1A1A1A` / `#4A4A4A` (30%)
- **Aksen:** Kuning stabilo `#FFD60A`, hijau `#70E000`, merah `#FF4D4F` (10%)

Detail lengkap → **`docs/design.md`**

---

## Quick Reference: Layout Tersedia

| Tipe | Kapan dipakai |
|---|---|
| `title-hero` | Slide pembuka, judul besar + doodle |
| `2-col-sketch` | Konsep kiri (ilustrasi), penjelasan kanan (teks) |
| `callout-box` | Satu fakta/definisi utama dalam kotak stabilo |
| `grid-2x2` | Perbandingan 4 poin atau pilihan |
| `quote-big` | Kutipan atau pesan emosional |
| `checklist` | CTA atau rangkuman akhir |
| `section-divider` | Pemisah antar bagian, ilustrasi full |

Detail setiap layout → **`docs/design.md`**
