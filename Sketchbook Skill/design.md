# design.md — Design Taste & Visual System

Dokumen ini adalah **kontrak visual** skill sketchbook-pptx.
Claude wajib membaca seluruh file ini sebelum mendesain atau mengedit slide apapun.

---

## Identitas Visual: "Sketchbook Educational"

> Bayangkan seorang guru muda yang kreatif merekap pelajaran di buku catatannya —
> ada sketsa pensil, stabilo warna-warni, stiker pixel-art, dan tulisan tangan yang rapi.
> Bukan slide korporat. Bukan presentasi template biasa.
> Ini adalah **halaman buku sketsa yang hidup**.

**Tiga kata kunci:** `hand-drawn` · `layered` · `energetic`

---

## 1. Palet Warna

### Proporsi 60 / 30 / 10

```
60% — Kanvas (background utama)
30% — Struktur (teks, outline, garis)
10% — Aksen (highlight, ornamen, CTA)
```

### Warna Resmi

| Peran | Nama | Hex | Catatan |
|---|---|---|---|
| **Background utama** | Krem kertas | `#FEFAE0` | Default semua slide |
| **Background alt** | Putih bersih | `#FFFFFF` | Untuk slide callout/quote |
| **Background gelap** | Navy sketsa | `#1B1F3B` | Hanya untuk section divider |
| **Teks utama** | Hitam tinta | `#1A1A1A` | Body & judul |
| **Teks sekunder** | Abu pensil | `#4A4A4A` | Sub-judul, caption |
| **Teks muted** | Abu muda | `#9A9A9A` | Label, metadata |
| **Aksen 1** | Kuning stabilo | `#FFD60A` | Highlight teks utama |
| **Aksen 2** | Hijau neon | `#70E000` | Aksen positif, CTA |
| **Aksen 3** | Merah pixel | `#FF4D4F` | Aksen peringatan, emosi |
| **Aksen 4** | Biru teal | `#00C9FF` | Aksen info, sparkle |
| **Outline shape** | Hitam tipis | `#1A1A1A` | Border kotak, frame |

### Aturan Kombinasi Warna

- **Jangan** pakai lebih dari 2 aksen dalam satu slide
- **Jangan** background gelap + aksen gelap (navy + merah = tidak terbaca)
- **Boleh** mix kuning stabilo + hijau neon dalam satu slide (kontras bagus)
- Background `#FEFAE0` + teks `#1A1A1A` = kombinasi default, selalu aman

### Dark Sandwich Method (untuk section divider)

```
Slide sebelumnya: background krem (terang)
Section divider:  background navy #1B1F3B (gelap) ← kontras dramatis
Slide sesudahnya: background krem (terang)
```

---

## 2. Tipografi

### Font Stack (urutan prioritas)

| Peran | Font Utama | Fallback | Dipakai untuk |
|---|---|---|---|
| **Display / Judul Hero** | `Caveat Bold` | `Patrick Hand` | Judul besar, pembuka |
| **Heading biasa** | `Nunito Bold` | `Arial Bold` | Judul slide isi |
| **Body teks** | `Nunito Regular` | `Calibri` | Penjelasan, poin |
| **Typewriter / Sub-judul** | `Courier New` | `Lucida Console` | Tagline, label, metadata |
| **Caption kecil** | `Nunito Light` | `Calibri` | Sumber, keterangan gambar |

> ⚠️ **JANGAN PERNAH** gunakan font `Aptos` — tidak tersedia di LibreOffice, akan jadi fallback jelek.

### Ukuran Teks per Level

```
Hero display   : 52–60pt  → Caveat Bold  → slide pembuka saja
H1 / Judul     : 40–44pt  → Nunito Bold  → satu per slide
H2 / Sub-judul : 28–32pt  → Courier New  → maks 1–2 per slide
Body           : 16–18pt  → Nunito       → maks 4–5 baris per blok
Caption        : 10–12pt  → Nunito Light → tidak lebih dari 1 baris
```

### Aturan Tipografi

- **Judul TIDAK rata tengah** kecuali slide quote/pesan emosional
- **Body selalu rata kiri** — tidak pernah justify
- **Spasi baris** (lnSpc) body: 150–160% dari ukuran font
- **Jangan bold semua** — gunakan bold hanya untuk kata kunci, max 30% dari teks body
- **Jangan italic** kecuali kutipan langsung

---

## 3. Background & Tekstur

### Motif Grid Kertas (wajib di semua slide kecuali section divider)

Background bukan polos — harus ada **grid kotak-kotak** layaknya graph paper:

```xml
<!-- Cara implementasi: shape grid tipis di layer paling bawah -->
<!-- Gunakan pattern fill atau gambar grid dari examples/media/grid-paper.png -->
<p:sp>
  <p:spPr>
    <a:xfrm>
      <a:off x="0" y="0"/>
      <a:ext cx="9144000" cy="5143500"/>
    </a:xfrm>
    <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
    <a:solidFill>
      <a:srgbClr val="FEFAE0"/>
    </a:solidFill>
    <!-- Overlay grid: tambah gambar grid-paper.png di atas ini dengan opacity 15% -->
  </p:spPr>
</p:sp>
```

> Opacity grid: **10–20%** — terlihat subtle, tidak mendominasi konten.

### Tape / Torn Paper Accent

Elemen **selotip kertas** di sudut atau tepi slide menambah kesan sketchbook:
- Posisi: pojok kiri atas, pojok kanan atas, atau sepanjang tepi atas
- Warna: krem tua `#E8DFB0` atau abu `#C0C0C0`
- Ukuran: lebar ±2cm, tinggi ±0.6cm, sedikit miring (rotasi 2–5 derajat)
- Gunakan asset dari `examples/media/tape-accent.png`

---

## 4. Elemen Dekoratif

### Sparkle / Bintang

Ornamen **sparkle** (✦ atau ★ empat/enam sudut) tersebar di area kosong:
- Ukuran: 24–48pt, jangan lebih besar
- Warna: mix kuning `#FFD60A`, biru `#00C9FF`, abu `#9A9A9A`
- Posisi: area kosong di tepi, tidak mengganggu teks
- Jangan lebih dari **4–5 sparkle per slide**

### Pixel-Art Ornamen

Elemen **8-bit / pixel-art** sebagai aksen pop:
- Pixel heart (merah `#FF4D4F`) — untuk slide emosi/motivasi
- Pixel arrow START (hijau `#70E000`) — untuk slide CTA/pembuka
- Pixel star — untuk slide pencapaian
- Gunakan asset dari `examples/media/pixel-*.png`
- Ukuran: 80–120pt, jangan terlalu dominan
- Maksimal **1 pixel-art ornamen per slide**

### Scribble / Garis Coretan Neon

Garis coretan organik (seperti benang kusut) sebagai elemen dramatis:
- Warna: hijau neon `#70E000` atau biru `#00C9FF`
- Dipakai di **slide hero/pembuka** sebagai elemen utama visual
- Bukan dekorasi background — ini elemen focal point
- Gunakan asset `examples/media/scribble-neon.png`

### Ikon Outline / Stroke

Ikon bergaya **outline stroke** (bukan flat solid, bukan filled):
- Stroke weight: 2–3pt
- Warna: hitam `#1A1A1A` atau abu `#4A4A4A`
- Style: sederhana, satu warna, tidak ada shadow
- Sumber: Phosphor Icons (`@phosphor-icons`) untuk web, atau SVG dari `examples/media/icons/`

---

## 5. Layout Variety

**Wajib variasi** — jangan 2 slide berturut-turut dengan layout yang sama.

### Layout 1: `title-hero`
```
┌─────────────────────────────────────────┐
│  [tape accent]              [sparkle]   │
│                                         │
│  JUDUL BESAR          [ilustrasi        │
│  (Caveat Bold)         sketsa           │
│                        karakter]        │
│  Sub-judul                              │
│  (Courier New)    [pixel-art ornamen]   │
│                                         │
│  [sparkle]              [sparkle]       │
└─────────────────────────────────────────┘
```
- Teks: kiri (40% lebar)
- Ilustrasi: kanan (50% lebar), sedikit melewati tengah
- Judul: Caveat Bold 52–60pt
- Sub-judul: Courier New 24–28pt, background krem tua

### Layout 2: `2-col-sketch`
```
┌─────────────────────────────────────────┐
│  Judul slide                            │
│  ─────────────────────────────          │
│  [ikon/ilustrasi] │ • Poin pertama      │
│                   │ • Poin kedua        │
│  (40% kiri)       │ • Poin ketiga       │
│                   │                     │
│                   │ [callout kecil]     │
└─────────────────────────────────────────┘
```
- Kiri: visual (ikon besar, ilustrasi, atau chart)
- Kanan: teks body dengan bullet `→`
- Divider: garis vertikal tipis `#4A4A4A`, 1pt

### Layout 3: `callout-box`
```
┌─────────────────────────────────────────┐
│  Judul kecil                            │
│                                         │
│  ╔══════════════════════════════════╗   │
│  ║  DEFINISI / FAKTA UTAMA          ║   │
│  ║  (teks besar, Nunito Bold)       ║   │
│  ╚══════════════════════════════════╝   │
│                                         │
│  Penjelasan tambahan di bawah           │
└─────────────────────────────────────────┘
```
- Kotak: background kuning `#FFD60A` atau hijau `#70E000`
- Border: outline hitam 2pt, rounded corner kecil
- Teks dalam kotak: Nunito Bold, 24–32pt, hitam

### Layout 4: `grid-2x2`
```
┌─────────────────────────────────────────┐
│  Judul                                  │
│  ┌──────────┐  ┌──────────┐            │
│  │ [ikon]   │  │ [ikon]   │            │
│  │ Label    │  │ Label    │            │
│  └──────────┘  └──────────┘            │
│  ┌──────────┐  ┌──────────┐            │
│  │ [ikon]   │  │ [ikon]   │            │
│  │ Label    │  │ Label    │            │
│  └──────────┘  └──────────┘            │
└─────────────────────────────────────────┘
```
- Setiap cell: background putih `#FFFFFF`, border `#1A1A1A` 1.5pt
- Ikon: 48–64pt, outline style
- Label: Nunito Bold 16–18pt

### Layout 5: `quote-big`
```
┌─────────────────────────────────────────┐
│                                         │
│   "                                     │
│   Teks kutipan besar                    │
│   ditulis di sini                       │
│   dengan Caveat Bold                    │
│                          "              │
│                   — Sumber              │
│                                         │
└─────────────────────────────────────────┘
```
- Background: putih `#FFFFFF` atau navy `#1B1F3B`
- Tanda kutip `"`: Caveat Bold, 120pt, aksen warna
- Teks: Caveat Bold 36–44pt, rata tengah
- Sumber: Courier New 14pt, muted

### Layout 6: `checklist`
```
┌─────────────────────────────────────────┐
│  Judul / Kesimpulan                     │
│                                         │
│  ☐ Item pertama                         │
│  ☐ Item kedua                           │
│  ☐ Item ketiga                          │
│                                         │
│  [CTA button shape]                     │
└─────────────────────────────────────────┘
```
- Checkbox: shape kotak kecil 20x20pt, border 2pt hitam
- CTA button: shape rounded rect, background hijau `#70E000`

### Layout 7: `section-divider`
```
┌─────────────────────────────────────────┐
│  (background navy #1B1F3B)              │
│                                         │
│         BAGIAN 02                       │
│         (Nunito, kecil, putih muted)    │
│                                         │
│         Nama Bagian                     │
│         (Caveat Bold, besar, putih)     │
│                                         │
│  [sparkle putih]         [sparkle]      │
└─────────────────────────────────────────┘
```

---

## 6. Hierarki Visual per Slide

**Satu slide = satu pesan utama.**

```
Level 1 (focal point)  : 1 elemen — judul ATAU ilustrasi ATAU callout box
Level 2 (pendukung)    : 1–2 elemen — sub-judul, body teks, ikon
Level 3 (atmosphere)   : dekorasi — sparkle, tape, grid background
```

> Kalau ada 2 elemen yang sama-sama ingin jadi focal point → pecah jadi 2 slide.

---

## 7. ❌ AVOID LIST — Jangan Pernah Lakukan

```
✗ Background polos putih #FFFFFF tanpa grid — terlihat kosong & korporat
✗ Teks rata tengah untuk body — hanya judul & quote yang boleh center
✗ Lebih dari 2 aksen warna dalam satu slide
✗ Layout yang sama di 2 slide berturut-turut
✗ Slide tanpa elemen visual sama sekali (ikon, ilustrasi, atau shape)
✗ Font Aptos — tidak tersedia di LibreOffice
✗ Bold SEMUA teks dalam satu paragraf
✗ Bullet unicode langsung (•) — gunakan <a:buChar>
✗ Stripe warna vertikal/horizontal di tepi slide — terlihat template AI
✗ Shadow teks (glow effect) — bukan gaya sketchbook
✗ Gradien di background slide biasa — hanya boleh di section divider
✗ Teks terlalu kecil: body minimum 16pt, caption minimum 10pt
✗ Margin terlalu sempit: teks tidak boleh dalam 0.5 inci dari tepi
✗ Lebih dari 5 sparkle ornamen per slide
✗ Lebih dari 1 pixel-art ornamen per slide
✗ Garis bawah dekoratif di bawah judul — bukan gaya ini
✗ Semua slide pakai judul di posisi yang sama persis
```

---

## 8. Checklist Desain Sebelum QA

Sebelum lanjut ke `qa.md`, pastikan setiap slide sudah:

- [ ] Punya background grid (bukan polos)
- [ ] Punya minimal 1 elemen visual (bukan hanya teks)
- [ ] Tidak lebih dari 2 aksen warna
- [ ] Layout berbeda dari slide sebelumnya
- [ ] Teks tidak overflow bounding box
- [ ] Font dari safe list (Caveat, Nunito, Courier New, Arial, Calibri)
- [ ] Margin aman ≥ 0.5 inci dari semua tepi
- [ ] Satu pesan utama per slide
