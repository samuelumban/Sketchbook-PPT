#!/usr/bin/env python3
"""
unpack.py — Ekstrak file .pptx ke folder XML yang bisa diedit

Usage:
    python scripts/office/unpack.py input.pptx unpacked/
    python scripts/office/unpack.py input.pptx unpacked/ --clean

Options:
    --clean     Hapus folder output dulu jika sudah ada
    --verbose   Tampilkan detail tiap file yang diekstrak
"""

import argparse
import os
import shutil
import sys
import zipfile
from pathlib import Path


def unpack(input_path: str, output_dir: str, clean: bool = False, verbose: bool = False):
    input_path = Path(input_path)
    output_dir = Path(output_dir)

    # --- Validasi input ---
    if not input_path.exists():
        print(f"❌ File tidak ditemukan: {input_path}")
        sys.exit(1)

    suffix = input_path.suffix.lower()
    if suffix not in (".pptx", ".potx"):
        print(f"❌ Format tidak didukung: {suffix} (harus .pptx atau .potx)")
        sys.exit(1)

    # --- Bersihkan output jika diminta ---
    if output_dir.exists():
        if clean:
            print(f"🗑️  Menghapus folder lama: {output_dir}")
            shutil.rmtree(output_dir)
        else:
            print(f"⚠️  Folder sudah ada: {output_dir}")
            print(f"   Gunakan --clean untuk menimpa, atau pilih nama folder lain.")
            sys.exit(1)

    output_dir.mkdir(parents=True, exist_ok=True)

    # --- Ekstrak ZIP (PPTX = ZIP) ---
    print(f"📦 Mengekstrak: {input_path} → {output_dir}/")

    extracted_count = 0
    with zipfile.ZipFile(input_path, "r") as zf:
        members = zf.namelist()
        for member in members:
            zf.extract(member, output_dir)
            extracted_count += 1
            if verbose:
                print(f"   ✓ {member}")

    print(f"✅ Selesai: {extracted_count} file diekstrak ke {output_dir}/")

    # --- Tampilkan struktur ringkas ---
    print("\n📁 Struktur folder:")
    _print_tree(output_dir, max_depth=3)

    # --- Info slide ---
    slides_dir = output_dir / "ppt" / "slides"
    if slides_dir.exists():
        slide_files = sorted([f for f in slides_dir.iterdir()
                               if f.name.startswith("slide") and f.suffix == ".xml"])
        print(f"\n🎞️  Ditemukan {len(slide_files)} slide:")
        for sf in slide_files:
            size_kb = sf.stat().st_size / 1024
            print(f"   • {sf.name} ({size_kb:.1f} KB)")
    else:
        print("\n⚠️  Folder ppt/slides/ tidak ditemukan — file mungkin bukan PPTX valid")

    print(f"\n💡 Edit slide di: {output_dir}/ppt/slides/slideN.xml")
    print(f"   Setelah selesai, jalankan:")
    print(f"   python scripts/office/pack.py {output_dir}/ output.pptx --original {input_path}")


def _print_tree(path: Path, prefix: str = "", max_depth: int = 3, current_depth: int = 0):
    """Print struktur folder sampai kedalaman tertentu."""
    if current_depth >= max_depth:
        return

    items = sorted(path.iterdir(), key=lambda p: (p.is_file(), p.name))
    for i, item in enumerate(items):
        is_last = i == len(items) - 1
        connector = "└── " if is_last else "├── "
        size_info = ""
        if item.is_file():
            size_kb = item.stat().st_size / 1024
            size_info = f" ({size_kb:.0f}KB)"
        print(f"{prefix}{connector}{item.name}{size_info}")

        if item.is_dir() and current_depth + 1 < max_depth:
            extension = "    " if is_last else "│   "
            _print_tree(item, prefix + extension, max_depth, current_depth + 1)


def main():
    parser = argparse.ArgumentParser(
        description="Ekstrak file .pptx ke folder XML yang bisa diedit",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Contoh:
  python scripts/office/unpack.py input.pptx unpacked/
  python scripts/office/unpack.py input.pptx unpacked/ --clean
  python scripts/office/unpack.py template.potx unpacked/ --clean --verbose
        """
    )
    parser.add_argument("input", help="Path ke file .pptx atau .potx")
    parser.add_argument("output", help="Folder tujuan ekstraksi")
    parser.add_argument("--clean", action="store_true",
                        help="Hapus folder output dulu jika sudah ada")
    parser.add_argument("--verbose", action="store_true",
                        help="Tampilkan detail tiap file yang diekstrak")

    args = parser.parse_args()
    unpack(args.input, args.output, clean=args.clean, verbose=args.verbose)


if __name__ == "__main__":
    main()
