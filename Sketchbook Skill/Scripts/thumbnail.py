#!/usr/bin/env python3
"""
thumbnail.py — Render preview grid semua slide dari file .pptx sebagai JPEG

Menggunakan LibreOffice untuk konversi ke PDF, lalu pdf2image untuk render per halaman.

Usage:
    python scripts/thumbnail.py input.pptx
    python scripts/thumbnail.py input.pptx --output qa_thumbnails/
    python scripts/thumbnail.py input.pptx --grid --output qa_output/slide_grid.jpg
    python scripts/thumbnail.py input.pptx --dpi 200

Options:
    --output    Folder tujuan thumbnail (default: thumbnails/)
    --grid      Buat satu gambar grid gabungan semua slide
    --dpi       Resolusi render (default: 150)
    --cols      Jumlah kolom di grid (default: auto)
    --width     Lebar tiap thumbnail dalam pixel (default: 480)
    --verbose   Tampilkan detail proses
"""

import argparse
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def find_libreoffice() -> str:
    """Cari executable LibreOffice."""
    candidates = [
        "libreoffice", "soffice",
        "/usr/bin/libreoffice", "/usr/bin/soffice",
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
        r"C:\Program Files\LibreOffice\program\soffice.exe",
    ]
    for c in candidates:
        if shutil.which(c):
            return c
        if os.path.isfile(c):
            return c
    return None


def check_pdf2image() -> bool:
    """Cek apakah pdf2image tersedia."""
    try:
        import pdf2image
        return True
    except ImportError:
        return False


def check_pillow() -> bool:
    """Cek apakah Pillow tersedia."""
    try:
        from PIL import Image
        return True
    except ImportError:
        return False


def pptx_to_pdf(input_path: Path, output_pdf: Path, timeout: int = 60, verbose: bool = False) -> bool:
    """Konversi PPTX ke PDF via LibreOffice."""
    soffice = find_libreoffice()
    if not soffice:
        print("❌ LibreOffice tidak ditemukan. Install: sudo apt install libreoffice")
        return False

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        tmp_input = tmpdir / input_path.name
        shutil.copy2(input_path, tmp_input)

        cmd = [
            soffice, "--headless", "--norestore",
            "--convert-to", "pdf",
            "--outdir", str(tmpdir),
            str(tmp_input),
        ]

        if verbose:
            print(f"   Command: {' '.join(cmd)}")

        try:
            result = subprocess.run(
                cmd,
                capture_output=not verbose,
                text=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            print(f"❌ Timeout saat konversi PDF ({timeout}s)")
            return False

        if result.returncode != 0:
            print(f"❌ LibreOffice gagal (code {result.returncode})")
            if not verbose and result.stderr:
                print(f"   {result.stderr[:300]}")
            return False

        tmp_pdf = tmpdir / (tmp_input.stem + ".pdf")
        if not tmp_pdf.exists():
            pdfs = list(tmpdir.glob("*.pdf"))
            if pdfs:
                tmp_pdf = pdfs[0]
            else:
                print("❌ PDF tidak dihasilkan LibreOffice")
                return False

        output_pdf.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(tmp_pdf, output_pdf)

    return output_pdf.exists()


def render_thumbnails_pdf2image(
    pdf_path: Path,
    output_dir: Path,
    dpi: int = 150,
    width: int = 480,
    verbose: bool = False,
) -> list:
    """
    Render tiap halaman PDF ke JPEG menggunakan pdf2image.
    Return: list path file JPEG yang dihasilkan.
    """
    from pdf2image import convert_from_path

    output_dir.mkdir(parents=True, exist_ok=True)

    if verbose:
        print(f"   Rendering PDF dengan dpi={dpi}...")

    pages = convert_from_path(str(pdf_path), dpi=dpi)
    output_files = []

    for i, page in enumerate(pages):
        # Resize ke width yang diminta, pertahankan rasio
        orig_w, orig_h = page.size
        ratio = width / orig_w
        new_h = int(orig_h * ratio)
        page_resized = page.resize((width, new_h))

        out_path = output_dir / f"slide_{i+1:02d}.jpg"
        page_resized.save(str(out_path), "JPEG", quality=90)
        output_files.append(out_path)

        if verbose:
            print(f"   ✓ slide_{i+1:02d}.jpg ({width}x{new_h}px)")

    return output_files


def render_thumbnails_fallback(
    pdf_path: Path,
    output_dir: Path,
    dpi: int = 150,
    width: int = 480,
    verbose: bool = False,
) -> list:
    """
    Fallback renderer menggunakan pdftoppm (poppler-utils) jika pdf2image tidak ada.
    """
    pdftoppm = shutil.which("pdftoppm")
    if not pdftoppm:
        print("❌ pdf2image dan pdftoppm tidak ditemukan.")
        print("   Install salah satu:")
        print("   pip install pdf2image pillow")
        print("   sudo apt install poppler-utils")
        return []

    output_dir.mkdir(parents=True, exist_ok=True)
    prefix = output_dir / "slide"

    cmd = [
        pdftoppm,
        "-jpeg",
        "-r", str(dpi),
        "-scale-to-x", str(width),
        "-scale-to-y", "-1",
        str(pdf_path),
        str(prefix),
    ]

    if verbose:
        print(f"   Command: {' '.join(cmd)}")

    result = subprocess.run(cmd, capture_output=not verbose, text=True)
    if result.returncode != 0:
        print(f"❌ pdftoppm gagal: {result.stderr[:200]}")
        return []

    # pdftoppm menghasilkan slide-1.jpg, slide-2.jpg, dst
    # Rename ke slide_01.jpg, slide_02.jpg untuk konsistensi
    output_files = []
    raw_files = sorted(output_dir.glob("slide-*.jpg"))
    for i, f in enumerate(raw_files):
        new_name = output_dir / f"slide_{i+1:02d}.jpg"
        f.rename(new_name)
        output_files.append(new_name)

    return output_files


def build_grid(
    thumbnail_files: list,
    output_path: Path,
    cols: int = None,
    thumb_width: int = 480,
    padding: int = 16,
    bg_color: tuple = (254, 250, 224),  # #FEFAE0 krem kertas
    label_height: int = 28,
    verbose: bool = False,
) -> bool:
    """
    Buat satu gambar grid dari semua thumbnail.
    Setiap cell diberi label nomor slide di bawahnya.
    """
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("❌ Pillow tidak tersedia. Install: pip install pillow")
        return False

    if not thumbnail_files:
        print("❌ Tidak ada thumbnail untuk dibuat grid")
        return False

    n = len(thumbnail_files)

    # Auto-calculate cols jika tidak ditentukan
    if cols is None:
        cols = min(4, n)
        if n <= 2:
            cols = n
        elif n <= 6:
            cols = 3

    rows = math.ceil(n / cols)

    # Baca satu thumbnail untuk dapatkan dimensi
    sample = Image.open(thumbnail_files[0])
    thumb_w, thumb_h = sample.size
    sample.close()

    cell_w = thumb_w + padding * 2
    cell_h = thumb_h + padding * 2 + label_height
    grid_w = cell_w * cols
    grid_h = cell_h * rows

    # Buat canvas grid
    grid = Image.new("RGB", (grid_w, grid_h), bg_color)
    draw = ImageDraw.Draw(grid)

    # Coba load font, fallback ke default jika tidak ada
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
    except (OSError, IOError):
        font = ImageFont.load_default()
        font_small = font

    for i, thumb_path in enumerate(thumbnail_files):
        row = i // cols
        col = i % cols

        x_offset = col * cell_w + padding
        y_offset = row * cell_h + padding

        # Paste thumbnail
        try:
            thumb = Image.open(thumb_path)
            # Resize jika tidak sesuai
            if thumb.size != (thumb_w, thumb_h):
                thumb = thumb.resize((thumb_w, thumb_h))
            grid.paste(thumb, (x_offset, y_offset))
            thumb.close()
        except Exception as e:
            if verbose:
                print(f"   ⚠️  Gagal load {thumb_path.name}: {e}")
            # Gambar placeholder merah
            draw.rectangle(
                [x_offset, y_offset, x_offset + thumb_w, y_offset + thumb_h],
                fill=(255, 200, 200),
                outline=(200, 0, 0),
            )

        # Border tipis di sekitar thumbnail
        draw.rectangle(
            [x_offset - 1, y_offset - 1,
             x_offset + thumb_w + 1, y_offset + thumb_h + 1],
            outline=(180, 170, 140),
            width=1,
        )

        # Label nomor slide
        label = f"Slide {i+1}"
        label_x = x_offset + thumb_w // 2
        label_y = y_offset + thumb_h + 6

        # Shadow teks
        draw.text((label_x + 1, label_y + 1), label,
                  fill=(180, 170, 140), font=font, anchor="mt")
        # Teks utama
        draw.text((label_x, label_y), label,
                  fill=(26, 26, 26), font=font, anchor="mt")

    # Header info
    # (opsional: bisa ditambahkan title bar di atas grid)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    grid.save(str(output_path), "JPEG", quality=92)

    if verbose:
        grid_size_kb = output_path.stat().st_size / 1024
        print(f"   ✓ Grid: {grid_w}x{grid_h}px, {grid_size_kb:.1f}KB")

    return True


def render_thumbnails(
    input_path: str,
    output_dir: str = "thumbnails",
    make_grid: bool = False,
    grid_output: str = None,
    dpi: int = 150,
    cols: int = None,
    width: int = 480,
    verbose: bool = False,
):
    input_path = Path(input_path).resolve()
    output_dir = Path(output_dir)

    # --- Validasi ---
    if not input_path.exists():
        print(f"❌ File tidak ditemukan: {input_path}")
        sys.exit(1)

    if input_path.suffix.lower() not in (".pptx", ".potx", ".pdf"):
        print(f"❌ Format tidak didukung: {input_path.suffix}")
        sys.exit(1)

    print(f"🎞️  Rendering thumbnails: {input_path.name}")

    # --- Konversi ke PDF jika input adalah PPTX ---
    if input_path.suffix.lower() in (".pptx", ".potx"):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_pdf = Path(tmpdir) / (input_path.stem + ".pdf")
            print(f"   Mengkonversi ke PDF...")
            if not pptx_to_pdf(input_path, tmp_pdf, verbose=verbose):
                print("❌ Gagal konversi ke PDF")
                sys.exit(1)

            # Render thumbnails dari PDF
            thumbnail_files = _render_from_pdf(
                tmp_pdf, output_dir, dpi, width, verbose
            )
    else:
        # Input sudah PDF
        thumbnail_files = _render_from_pdf(
            input_path, output_dir, dpi, width, verbose
        )

    if not thumbnail_files:
        print("❌ Tidak ada thumbnail yang dihasilkan")
        sys.exit(1)

    # Tampilkan hasil
    print(f"\n✅ {len(thumbnail_files)} thumbnail disimpan di: {output_dir}/")
    for f in thumbnail_files:
        size_kb = f.stat().st_size / 1024
        print(f"   • {f.name} ({size_kb:.1f}KB)")

    # --- Buat grid jika diminta ---
    if make_grid or grid_output:
        grid_path = Path(grid_output) if grid_output else output_dir.parent / "slide_grid.jpg"
        print(f"\n🗂️  Membuat grid: {grid_path}")
        success = build_grid(
            thumbnail_files,
            grid_path,
            cols=cols,
            thumb_width=width,
            verbose=verbose,
        )
        if success:
            size_kb = grid_path.stat().st_size / 1024
            print(f"✅ Grid selesai: {grid_path} ({size_kb:.1f}KB)")
        else:
            print("⚠️  Grid gagal dibuat")

    print(f"\n💡 QA visual:")
    print(f"   Buka {output_dir}/ untuk inspeksi tiap slide")
    if make_grid or grid_output:
        grid_path = Path(grid_output) if grid_output else output_dir.parent / "slide_grid.jpg"
        print(f"   Atau buka grid: {grid_path}")


def _render_from_pdf(
    pdf_path: Path,
    output_dir: Path,
    dpi: int,
    width: int,
    verbose: bool,
) -> list:
    """Render PDF ke thumbnails, coba pdf2image dulu lalu fallback ke pdftoppm."""
    if check_pdf2image() and check_pillow():
        if verbose:
            print(f"   Menggunakan: pdf2image")
        return render_thumbnails_pdf2image(pdf_path, output_dir, dpi, width, verbose)
    else:
        if verbose:
            print(f"   pdf2image tidak ada, mencoba pdftoppm...")
        return render_thumbnails_fallback(pdf_path, output_dir, dpi, width, verbose)


def main():
    parser = argparse.ArgumentParser(
        description="Render preview grid semua slide dari file .pptx sebagai JPEG",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Dependency:
  pip install pdf2image pillow
  sudo apt install libreoffice poppler-utils

Contoh:
  # Render semua slide ke folder thumbnails/
  python scripts/thumbnail.py output.pptx

  # Render ke folder custom
  python scripts/thumbnail.py output.pptx --output qa_output/thumbnails/

  # Render + buat grid overview
  python scripts/thumbnail.py output.pptx --grid

  # Render grid saja ke path spesifik
  python scripts/thumbnail.py output.pptx --grid --output qa_output/slide_grid.jpg

  # Resolusi tinggi untuk QA detail
  python scripts/thumbnail.py output.pptx --dpi 200 --width 640
        """
    )
    parser.add_argument("input", help="Path ke file .pptx atau .pdf")
    parser.add_argument(
        "--output",
        default="thumbnails",
        help="Folder tujuan thumbnail atau path grid jika --grid (default: thumbnails/)",
    )
    parser.add_argument(
        "--grid",
        action="store_true",
        help="Buat satu gambar grid gabungan semua slide",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=150,
        help="Resolusi render dalam DPI (default: 150)",
    )
    parser.add_argument(
        "--cols",
        type=int,
        default=None,
        help="Jumlah kolom di grid (default: auto)",
    )
    parser.add_argument(
        "--width",
        type=int,
        default=480,
        help="Lebar tiap thumbnail dalam pixel (default: 480)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Tampilkan detail proses",
    )

    args = parser.parse_args()

    # Jika --grid dan --output adalah file .jpg/.png, treat sebagai grid output
    output_is_image = args.output.lower().endswith((".jpg", ".jpeg", ".png"))
    grid_output = args.output if (args.grid and output_is_image) else None
    output_dir = "thumbnails" if output_is_image else args.output

    render_thumbnails(
        input_path=args.input,
        output_dir=output_dir,
        make_grid=args.grid,
        grid_output=grid_output,
        dpi=args.dpi,
        cols=args.cols,
        width=args.width,
        verbose=args.verbose,
    )


if __name__ == "__main__":
    main()
