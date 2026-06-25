#!/usr/bin/env python3
"""
soffice.py — Konversi file .pptx ke PDF via LibreOffice headless

Usage:
    python scripts/office/soffice.py input.pptx output.pdf
    python scripts/office/soffice.py input.pptx output.pdf --timeout 120

Options:
    --timeout   Batas waktu konversi dalam detik (default: 60)
    --dpi       Resolusi render dalam DPI (default: 150)
    --verbose   Tampilkan output LibreOffice secara lengkap
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


# Lokasi LibreOffice yang umum di berbagai OS
LIBREOFFICE_CANDIDATES = [
    "libreoffice",                                      # Linux (PATH)
    "soffice",                                          # Linux alternatif
    "/usr/bin/libreoffice",                             # Linux absolute
    "/usr/bin/soffice",                                 # Linux absolute
    "/Applications/LibreOffice.app/Contents/MacOS/soffice",  # macOS
    r"C:\Program Files\LibreOffice\program\soffice.exe",     # Windows
    r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
]


def find_libreoffice() -> str:
    """Cari executable LibreOffice yang tersedia."""
    for candidate in LIBREOFFICE_CANDIDATES:
        if shutil.which(candidate):
            return candidate
        if os.path.isfile(candidate):
            return candidate
    return None


def convert_to_pdf(
    input_path: str,
    output_path: str,
    timeout: int = 60,
    verbose: bool = False,
) -> bool:
    input_path = Path(input_path).resolve()
    output_path = Path(output_path).resolve()

    # --- Validasi input ---
    if not input_path.exists():
        print(f"❌ File tidak ditemukan: {input_path}")
        sys.exit(1)

    if input_path.suffix.lower() not in (".pptx", ".potx", ".ppt"):
        print(f"❌ Format tidak didukung: {input_path.suffix}")
        sys.exit(1)

    # --- Cari LibreOffice ---
    soffice = find_libreoffice()
    if not soffice:
        print("❌ LibreOffice tidak ditemukan!")
        print("   Install dengan:")
        print("   Ubuntu/Debian : sudo apt install libreoffice")
        print("   macOS         : brew install --cask libreoffice")
        print("   Windows       : https://www.libreoffice.org/download/")
        sys.exit(1)

    print(f"🔧 LibreOffice ditemukan: {soffice}")

    # --- Siapkan folder output ---
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # LibreOffice headless akan output ke folder yang sama dengan input
    # Kita gunakan tempdir untuk menghindari konflik
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        # Copy input ke tmpdir supaya output juga masuk ke tmpdir
        tmp_input = tmpdir / input_path.name
        shutil.copy2(input_path, tmp_input)

        # --- Jalankan konversi ---
        cmd = [
            soffice,
            "--headless",
            "--norestore",
            "--nofirststartwizard",
            "--convert-to", "pdf",
            "--outdir", str(tmpdir),
            str(tmp_input),
        ]

        print(f"🔄 Mengkonversi: {input_path.name} → PDF")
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
            print(f"❌ Timeout ({timeout}s) — konversi terlalu lama")
            print(f"   Coba tingkatkan dengan --timeout 120")
            sys.exit(1)
        except FileNotFoundError:
            print(f"❌ LibreOffice tidak bisa dijalankan: {soffice}")
            sys.exit(1)

        if result.returncode != 0:
            print(f"❌ LibreOffice error (code {result.returncode})")
            if not verbose and result.stderr:
                print(f"   Stderr: {result.stderr[:500]}")
            sys.exit(1)

        # --- Cari file PDF hasil konversi ---
        expected_pdf = tmpdir / (tmp_input.stem + ".pdf")

        if not expected_pdf.exists():
            # Coba cari file PDF apapun di tmpdir
            pdf_files = list(tmpdir.glob("*.pdf"))
            if pdf_files:
                expected_pdf = pdf_files[0]
            else:
                print(f"❌ PDF tidak dihasilkan di {tmpdir}")
                if not verbose:
                    print(f"   Jalankan dengan --verbose untuk detail error")
                sys.exit(1)

        # --- Pindahkan ke output yang diminta ---
        shutil.move(str(expected_pdf), str(output_path))

    # --- Validasi hasil ---
    if not output_path.exists():
        print(f"❌ File output tidak ditemukan setelah konversi: {output_path}")
        sys.exit(1)

    size_kb = output_path.stat().st_size / 1024
    if size_kb < 1:
        print(f"⚠️  File PDF sangat kecil ({size_kb:.1f} KB) — mungkin kosong")
    else:
        print(f"✅ Konversi selesai: {output_path} ({size_kb:.1f} KB)")

    return True


def check_libreoffice():
    """Cek apakah LibreOffice tersedia dan tampilkan versinya."""
    soffice = find_libreoffice()
    if not soffice:
        print("❌ LibreOffice tidak ditemukan")
        return False

    try:
        result = subprocess.run(
            [soffice, "--version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        version = result.stdout.strip() or result.stderr.strip()
        print(f"✅ LibreOffice tersedia: {version}")
        print(f"   Path: {soffice}")
        return True
    except Exception as e:
        print(f"⚠️  LibreOffice ditemukan tapi gagal dijalankan: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Konversi file .pptx ke PDF via LibreOffice headless",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Contoh:
  python scripts/office/soffice.py output.pptx output.pdf
  python scripts/office/soffice.py output.pptx qa_output/output.pdf --timeout 120
  python scripts/office/soffice.py output.pptx output.pdf --verbose

Cek instalasi LibreOffice:
  python scripts/office/soffice.py --check
        """
    )
    parser.add_argument(
        "input",
        nargs="?",
        help="Path ke file .pptx input",
    )
    parser.add_argument(
        "output",
        nargs="?",
        help="Path ke file .pdf output",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=60,
        help="Batas waktu konversi dalam detik (default: 60)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Tampilkan output LibreOffice secara lengkap",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Hanya cek apakah LibreOffice tersedia",
    )

    args = parser.parse_args()

    if args.check:
        check_libreoffice()
        return

    if not args.input or not args.output:
        parser.print_help()
        print("\n❌ input dan output wajib diisi (kecuali pakai --check)")
        sys.exit(1)

    convert_to_pdf(
        args.input,
        args.output,
        timeout=args.timeout,
        verbose=args.verbose,
    )


if __name__ == "__main__":
    main()
