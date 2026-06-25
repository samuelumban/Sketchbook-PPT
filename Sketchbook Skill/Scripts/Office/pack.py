#!/usr/bin/env python3
"""
pack.py — Repack folder XML hasil edit kembali ke file .pptx

Usage:
    python scripts/office/pack.py unpacked/ output.pptx
    python scripts/office/pack.py unpacked/ output.pptx --original input.pptx

Options:
    --original  Path ke file .pptx asli — memastikan binary parts tidak hilang
    --overwrite Timpa output jika sudah ada (default: error jika ada)
    --verbose   Tampilkan detail tiap file yang dipack
"""

import argparse
import os
import shutil
import sys
import zipfile
from pathlib import Path


# Urutan content type yang benar untuk PPTX
# File-file ini harus masuk ke ZIP dalam urutan tertentu agar PowerPoint bisa membuka
PPTX_REQUIRED_FILES = [
    "[Content_Types].xml",
    "_rels/.rels",
]


def pack(
    input_dir: str,
    output_path: str,
    original_path: str = None,
    overwrite: bool = False,
    verbose: bool = False,
):
    input_dir = Path(input_dir)
    output_path = Path(output_path)

    # --- Validasi input dir ---
    if not input_dir.exists():
        print(f"❌ Folder tidak ditemukan: {input_dir}")
        sys.exit(1)

    content_types = input_dir / "[Content_Types].xml"
    if not content_types.exists():
        print(f"❌ Bukan folder PPTX valid: [Content_Types].xml tidak ditemukan di {input_dir}")
        print(f"   Pastikan folder ini hasil dari unpack.py")
        sys.exit(1)

    ppt_dir = input_dir / "ppt"
    if not ppt_dir.exists():
        print(f"❌ Folder ppt/ tidak ditemukan di {input_dir}")
        sys.exit(1)

    # --- Cek output ---
    if output_path.exists():
        if overwrite:
            print(f"🗑️  Menimpa file lama: {output_path}")
            output_path.unlink()
        else:
            print(f"❌ File output sudah ada: {output_path}")
            print(f"   Gunakan --overwrite untuk menimpa.")
            sys.exit(1)

    # Pastikan folder output ada
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # --- Jika ada original, copy dulu lalu update ---
    # Ini memastikan binary parts (font embed, dll) dari original tidak hilang
    if original_path:
        original_path = Path(original_path)
        if not original_path.exists():
            print(f"⚠️  File original tidak ditemukan: {original_path}")
            print(f"   Melanjutkan pack tanpa original...")
            original_path = None
        else:
            print(f"📋 Menggunakan original sebagai base: {original_path}")

    print(f"📦 Mempack: {input_dir}/ → {output_path}")

    packed_count = 0

    if original_path:
        # Strategy: copy original, lalu update dengan file dari input_dir
        shutil.copy2(original_path, output_path)

        # Baca semua file di input_dir
        edited_files = {}
        for file_path in input_dir.rglob("*"):
            if file_path.is_file():
                rel_path = file_path.relative_to(input_dir)
                edited_files[str(rel_path).replace("\\", "/")] = file_path

        # Update ZIP dengan file yang sudah diedit
        with zipfile.ZipFile(output_path, "a", compression=zipfile.ZIP_DEFLATED) as zf:
            existing = set(zf.namelist())
            for zip_name, file_path in edited_files.items():
                # Hapus entry lama jika ada (zipfile tidak bisa delete langsung,
                # jadi kita rebuild setelah ini)
                packed_count += 1
                if verbose:
                    status = "UPDATE" if zip_name in existing else "ADD"
                    print(f"   {status}: {zip_name}")

        # Rebuild ZIP bersih (zipfile Python tidak support delete entry)
        _rebuild_zip(output_path, edited_files, verbose)

    else:
        # Strategy: buat ZIP baru dari nol dari folder input_dir
        _build_zip_from_dir(input_dir, output_path, verbose)

    # Hitung hasil
    final_size = output_path.stat().st_size / 1024
    all_files = list(input_dir.rglob("*"))
    packed_count = sum(1 for f in all_files if f.is_file())

    print(f"✅ Selesai: {packed_count} file → {output_path} ({final_size:.1f} KB)")

    # --- Validasi cepat hasil pack ---
    _validate_output(output_path)


def _build_zip_from_dir(input_dir: Path, output_path: Path, verbose: bool = False):
    """Buat ZIP baru dari folder, dengan urutan file yang benar."""

    all_files = []
    for file_path in input_dir.rglob("*"):
        if file_path.is_file():
            rel_path = str(file_path.relative_to(input_dir)).replace("\\", "/")
            all_files.append((rel_path, file_path))

    # Sort: required files dulu, sisanya alphabetical
    def sort_key(item):
        rel_path, _ = item
        if rel_path == "[Content_Types].xml":
            return (0, rel_path)
        elif rel_path.startswith("_rels/"):
            return (1, rel_path)
        elif rel_path.startswith("ppt/slideMasters/"):
            return (2, rel_path)
        elif rel_path.startswith("ppt/slideLayouts/"):
            return (3, rel_path)
        elif rel_path.startswith("ppt/slides/") and "_rels" not in rel_path:
            return (4, rel_path)
        else:
            return (5, rel_path)

    all_files.sort(key=sort_key)

    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel_path, file_path in all_files:
            zf.write(file_path, rel_path)
            if verbose:
                size_kb = file_path.stat().st_size / 1024
                print(f"   ✓ {rel_path} ({size_kb:.1f}KB)")


def _rebuild_zip(output_path: Path, edited_files: dict, verbose: bool = False):
    """Rebuild ZIP: gabung file dari original dengan override dari edited_files."""

    temp_path = output_path.with_suffix(".tmp.pptx")

    # Baca semua dari output_path (yang sudah di-copy dari original)
    original_contents = {}
    with zipfile.ZipFile(output_path, "r") as zf:
        for name in zf.namelist():
            original_contents[name] = zf.read(name)

    # Override dengan file yang sudah diedit
    for zip_name, file_path in edited_files.items():
        original_contents[zip_name] = file_path.read_bytes()
        if verbose:
            action = "updated" if zip_name in original_contents else "added"
            print(f"   ✓ {action}: {zip_name}")

    # Tulis ulang ke file temp
    with zipfile.ZipFile(temp_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        # [Content_Types].xml harus pertama
        if "[Content_Types].xml" in original_contents:
            zf.writestr("[Content_Types].xml", original_contents["[Content_Types].xml"])

        for name, data in original_contents.items():
            if name == "[Content_Types].xml":
                continue  # sudah ditulis
            zf.writestr(name, data)

    # Replace original dengan rebuilt
    output_path.unlink()
    temp_path.rename(output_path)


def _validate_output(output_path: Path):
    """Validasi cepat file PPTX hasil pack."""
    print("\n🔍 Validasi output...")

    try:
        with zipfile.ZipFile(output_path, "r") as zf:
            names = zf.namelist()

        required = ["[Content_Types].xml", "_rels/.rels", "ppt/presentation.xml"]
        all_ok = True
        for req in required:
            if req in names:
                print(f"   ✅ {req}")
            else:
                print(f"   ❌ MISSING: {req}")
                all_ok = False

        slide_count = sum(
            1 for n in names
            if n.startswith("ppt/slides/slide") and n.endswith(".xml")
            and "_rels" not in n
        )
        print(f"   ✅ Slide ditemukan: {slide_count}")

        if all_ok:
            print(f"\n✅ File valid dan siap digunakan: {output_path}")
        else:
            print(f"\n⚠️  File mungkin bermasalah — cek error di atas")

    except zipfile.BadZipFile:
        print(f"   ❌ File corrupt — bukan ZIP valid")
        print(f"      Coba ulangi pack dari folder unpacked yang bersih")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Repack folder XML hasil edit kembali ke file .pptx",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Contoh:
  # Pack dari nol
  python scripts/office/pack.py unpacked/ output.pptx

  # Pack dengan original sebagai base (direkomendasikan)
  python scripts/office/pack.py unpacked/ output.pptx --original input.pptx

  # Pack + overwrite jika output sudah ada
  python scripts/office/pack.py unpacked/ output.pptx --original input.pptx --overwrite
        """
    )
    parser.add_argument("input_dir", help="Folder hasil unpack.py")
    parser.add_argument("output", help="Path file .pptx output")
    parser.add_argument(
        "--original",
        help="File .pptx asli sebagai base (memastikan binary parts tidak hilang)",
        default=None,
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Timpa file output jika sudah ada",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Tampilkan detail tiap file yang dipack",
    )

    args = parser.parse_args()
    pack(
        args.input_dir,
        args.output,
        original_path=args.original,
        overwrite=args.overwrite,
        verbose=args.verbose,
    )


if __name__ == "__main__":
    main()
