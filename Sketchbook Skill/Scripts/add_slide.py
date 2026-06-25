#!/usr/bin/env python3
"""
add_slide.py — Duplikasi slide dari posisi source ke posisi target

Usage:
    python scripts/add_slide.py unpacked/ --source 1 --position 3
    python scripts/add_slide.py unpacked/ --source 2 --position end
    python scripts/add_slide.py unpacked/ --source 1 --count 3

Options:
    --source    Nomor slide yang akan diduplikasi (1-based)
    --position  Posisi tujuan (1-based, atau "end" untuk akhir)
    --count     Jumlah duplikat yang dibuat (default: 1)
    --verbose   Tampilkan detail operasi XML
"""

import argparse
import copy
import os
import re
import shutil
import sys
from pathlib import Path
from lxml import etree


# Namespace PPTX yang sering dipakai
NSMAP = {
    "a":   "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p":   "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r":   "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
}


def parse_xml(path: Path) -> etree._Element:
    """Parse file XML dengan error handling."""
    try:
        parser = etree.XMLParser(remove_blank_text=False)
        return etree.parse(str(path), parser).getroot()
    except etree.XMLSyntaxError as e:
        print(f"❌ XML syntax error di {path}: {e}")
        sys.exit(1)


def write_xml(root: etree._Element, path: Path):
    """Tulis XML ke file dengan formatting yang konsisten."""
    tree = etree.ElementTree(root)
    tree.write(
        str(path),
        xml_declaration=True,
        encoding="UTF-8",
        standalone=True,
    )


def get_slides_dir(unpacked_dir: Path) -> Path:
    slides_dir = unpacked_dir / "ppt" / "slides"
    if not slides_dir.exists():
        print(f"❌ Folder slides tidak ditemukan: {slides_dir}")
        sys.exit(1)
    return slides_dir


def get_slide_files(slides_dir: Path) -> list:
    """Ambil daftar slide XML terurut (slide1.xml, slide2.xml, ...)."""
    files = []
    for f in slides_dir.iterdir():
        if f.name.startswith("slide") and f.suffix == ".xml" and "_rels" not in str(f):
            match = re.match(r"slide(\d+)\.xml", f.name)
            if match:
                files.append((int(match.group(1)), f))
    return sorted(files, key=lambda x: x[0])


def get_next_slide_id(slides_dir: Path) -> int:
    """Dapatkan ID slide berikutnya yang belum dipakai."""
    existing = get_slide_files(slides_dir)
    if not existing:
        return 1
    return max(num for num, _ in existing) + 1


def copy_slide_media(
    source_rels_path: Path,
    dest_rels_path: Path,
    unpacked_dir: Path,
    verbose: bool = False,
) -> dict:
    """
    Copy media (gambar, dll) yang direferensikan slide source ke folder media.
    Return mapping: old rId → new rId (jika ada perubahan).
    """
    media_dir = unpacked_dir / "ppt" / "media"
    media_dir.mkdir(exist_ok=True)

    if not source_rels_path.exists():
        return {}

    rels_root = parse_xml(source_rels_path)
    remap = {}

    for rel in rels_root.findall(".//{http://schemas.openxmlformats.org/package/2006/relationships}Relationship"):
        target = rel.get("Target", "")
        rel_type = rel.get("Type", "")
        r_id = rel.get("Id", "")

        # Hanya copy file media (bukan layout/theme reference)
        if "../media/" in target:
            media_filename = target.split("/")[-1]
            source_media = unpacked_dir / "ppt" / "media" / media_filename

            if source_media.exists():
                # Media sudah ada — tidak perlu copy ulang, cukup pertahankan referensi
                if verbose:
                    print(f"   📎 Media retained: {media_filename} ({r_id})")
            else:
                if verbose:
                    print(f"   ⚠️  Media tidak ditemukan: {media_filename}")

    return remap


def duplicate_slide(
    unpacked_dir: Path,
    source_num: int,
    position: int,
    verbose: bool = False,
) -> int:
    """
    Duplikasi slide[source_num] ke posisi[position].
    Return: nomor slide baru yang dibuat.
    """
    slides_dir = get_slides_dir(unpacked_dir)
    rels_dir = slides_dir / "_rels"
    rels_dir.mkdir(exist_ok=True)

    slide_files = get_slide_files(slides_dir)
    total = len(slide_files)

    # Validasi source
    if source_num < 1 or source_num > total:
        print(f"❌ Slide source {source_num} tidak ada (total: {total} slide)")
        sys.exit(1)

    # Resolve position
    if position == "end" or position > total:
        position = total + 1
    position = max(1, min(position, total + 1))

    print(f"📋 Duplikasi slide {source_num} → posisi {position}")

    source_path = slides_dir / f"slide{source_num}.xml"
    source_rels = rels_dir / f"slide{source_num}.xml.rels"

    # Dapatkan ID baru
    new_id = get_next_slide_id(slides_dir)
    new_path = slides_dir / f"slide{new_id}.xml"
    new_rels = rels_dir / f"slide{new_id}.xml.rels"

    # Copy file slide
    shutil.copy2(source_path, new_path)
    if verbose:
        print(f"   ✓ Copied: {source_path.name} → {new_path.name}")

    # Copy file rels jika ada
    if source_rels.exists():
        shutil.copy2(source_rels, new_rels)
        if verbose:
            print(f"   ✓ Copied: {source_rels.name} → {new_rels.name}")

    # Copy media yang direferensikan
    copy_slide_media(source_rels, new_rels, unpacked_dir, verbose)

    # Update presentation.xml — daftarkan slide baru di sldIdLst
    _register_slide_in_presentation(unpacked_dir, new_id, position, verbose)

    # Reorder slide files agar nomor file = urutan di presentasi
    _reorder_slides(unpacked_dir, verbose)

    print(f"✅ Slide baru dibuat di posisi {position}")
    print(f"   Edit konten di: ppt/slides/slide{position}.xml")
    print(f"   (Nomor file disesuaikan dengan urutan setelah reorder)")

    return position


def _register_slide_in_presentation(
    unpacked_dir: Path,
    new_slide_num: int,
    position: int,
    verbose: bool = False,
):
    """Daftarkan slide baru di ppt/presentation.xml dan _rels/presentation.xml.rels."""

    prs_path = unpacked_dir / "ppt" / "presentation.xml"
    prs_rels_path = unpacked_dir / "ppt" / "_rels" / "presentation.xml.rels"

    if not prs_path.exists():
        print(f"⚠️  presentation.xml tidak ditemukan — skip registrasi")
        return

    # --- Update presentation.xml.rels ---
    if prs_rels_path.exists():
        rels_root = parse_xml(prs_rels_path)
        ns = "http://schemas.openxmlformats.org/package/2006/relationships"

        # Cari rId tertinggi yang sudah ada
        existing_ids = []
        for rel in rels_root.findall(f"{{{ns}}}Relationship"):
            rid = rel.get("Id", "")
            match = re.match(r"rId(\d+)", rid)
            if match:
                existing_ids.append(int(match.group(1)))

        new_rid_num = max(existing_ids, default=0) + 1
        new_rid = f"rId{new_rid_num}"

        # Tambah relasi baru
        new_rel = etree.SubElement(rels_root, f"{{{ns}}}Relationship")
        new_rel.set("Id", new_rid)
        new_rel.set("Type", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide")
        new_rel.set("Target", f"slides/slide{new_slide_num}.xml")

        write_xml(rels_root, prs_rels_path)
        if verbose:
            print(f"   ✓ Registered in presentation.xml.rels: {new_rid} → slide{new_slide_num}.xml")
    else:
        new_rid = f"rId{new_slide_num + 10}"  # fallback
        if verbose:
            print(f"   ⚠️  presentation.xml.rels tidak ditemukan")

    # --- Update presentation.xml sldIdLst ---
    prs_root = parse_xml(prs_path)
    p_ns = "http://schemas.openxmlformats.org/presentationml/2006/main"
    r_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

    sld_id_lst = prs_root.find(f"{{{p_ns}}}sldIdLst")
    if sld_id_lst is None:
        print(f"⚠️  sldIdLst tidak ditemukan di presentation.xml")
        return

    # Cari id tertinggi
    existing_sld_ids = []
    for sld in sld_id_lst.findall(f"{{{p_ns}}}sldId"):
        id_val = sld.get("id")
        if id_val and id_val.isdigit():
            existing_sld_ids.append(int(id_val))

    new_sld_id = max(existing_sld_ids, default=255) + 1

    # Buat elemen sldId baru
    new_sld = etree.Element(f"{{{p_ns}}}sldId")
    new_sld.set("id", str(new_sld_id))
    new_sld.set(f"{{{r_ns}}}id", new_rid)

    # Insert di posisi yang tepat (0-based index = position - 1)
    children = list(sld_id_lst)
    insert_idx = min(position - 1, len(children))
    sld_id_lst.insert(insert_idx, new_sld)

    write_xml(prs_root, prs_path)
    if verbose:
        print(f"   ✓ Registered in presentation.xml sldIdLst: id={new_sld_id} at position {position}")


def _reorder_slides(unpacked_dir: Path, verbose: bool = False):
    """
    Rename file slide agar nomor file = urutan di presentation.xml.
    Ini penting agar editing.md konsisten: 'edit slide3.xml = edit slide ke-3'.
    """
    prs_path = unpacked_dir / "ppt" / "presentation.xml"
    slides_dir = get_slides_dir(unpacked_dir)
    rels_dir = slides_dir / "_rels"

    if not prs_path.exists():
        return

    prs_root = parse_xml(prs_path)
    p_ns = "http://schemas.openxmlformats.org/presentationml/2006/main"
    r_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

    sld_id_lst = prs_root.find(f"{{{p_ns}}}sldIdLst")
    if sld_id_lst is None:
        return

    # Dapatkan urutan slide dari presentation.xml
    prs_rels_path = unpacked_dir / "ppt" / "_rels" / "presentation.xml.rels"
    if not prs_rels_path.exists():
        return

    rels_root = parse_xml(prs_rels_path)
    rel_ns = "http://schemas.openxmlformats.org/package/2006/relationships"

    # Build map: rId → filename
    rid_to_file = {}
    for rel in rels_root.findall(f"{{{rel_ns}}}Relationship"):
        if "slide" in rel.get("Type", ""):
            target = rel.get("Target", "")
            filename = target.split("/")[-1]
            rid_to_file[rel.get("Id")] = filename

    # Urutan yang diinginkan dari sldIdLst
    ordered_files = []
    for sld in sld_id_lst.findall(f"{{{p_ns}}}sldId"):
        rid = sld.get(f"{{{r_ns}}}id")
        if rid and rid in rid_to_file:
            ordered_files.append(rid_to_file[rid])

    # Rename ke temp dulu untuk menghindari konflik
    temp_map = {}
    for i, filename in enumerate(ordered_files):
        src = slides_dir / filename
        if src.exists():
            tmp = slides_dir / f"__tmp_{i}_{filename}"
            src.rename(tmp)
            temp_map[tmp] = slides_dir / f"slide{i+1}.xml"

            # Rename rels juga
            src_rels = rels_dir / f"{filename}.rels"
            if src_rels.exists():
                tmp_rels = rels_dir / f"__tmp_{i}_{filename}.rels"
                src_rels.rename(tmp_rels)
                temp_map[tmp_rels] = rels_dir / f"slide{i+1}.xml.rels"

    # Rename dari temp ke final
    for tmp, final in temp_map.items():
        if tmp.exists():
            tmp.rename(final)
            if verbose:
                print(f"   ✓ Renamed: {tmp.name} → {final.name}")

    # Update presentation.xml.rels agar Target sesuai nama baru
    rels_root = parse_xml(prs_rels_path)
    for i, filename in enumerate(ordered_files):
        new_filename = f"slide{i+1}.xml"
        for rel in rels_root.findall(f"{{{rel_ns}}}Relationship"):
            if rel.get("Target", "").endswith(filename):
                rel.set("Target", f"slides/{new_filename}")

    write_xml(rels_root, prs_rels_path)


def main():
    parser = argparse.ArgumentParser(
        description="Duplikasi slide dari posisi source ke posisi target",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Contoh:
  # Duplikasi slide 1 ke posisi 3
  python scripts/add_slide.py unpacked/ --source 1 --position 3

  # Duplikasi slide 2 ke akhir presentasi
  python scripts/add_slide.py unpacked/ --source 2 --position end

  # Buat 3 duplikat slide 1 di akhir
  python scripts/add_slide.py unpacked/ --source 1 --position end --count 3

  # Dengan detail verbose
  python scripts/add_slide.py unpacked/ --source 1 --position 2 --verbose
        """
    )
    parser.add_argument("unpacked_dir", help="Folder hasil unpack.py")
    parser.add_argument(
        "--source",
        type=int,
        required=True,
        help="Nomor slide yang akan diduplikasi (1-based)",
    )
    parser.add_argument(
        "--position",
        default="end",
        help="Posisi tujuan (1-based integer, atau 'end')",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=1,
        help="Jumlah duplikat yang dibuat (default: 1)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Tampilkan detail operasi XML",
    )

    args = parser.parse_args()

    # Parse position
    if args.position == "end":
        position = "end"
    else:
        try:
            position = int(args.position)
        except ValueError:
            print(f"❌ --position harus berupa angka atau 'end', bukan: {args.position}")
            sys.exit(1)

    unpacked_dir = Path(args.unpacked_dir)
    if not unpacked_dir.exists():
        print(f"❌ Folder tidak ditemukan: {unpacked_dir}")
        sys.exit(1)

    # Buat duplikat sebanyak --count
    current_position = position
    for i in range(args.count):
        if args.count > 1:
            print(f"\n[{i+1}/{args.count}]")
        new_pos = duplicate_slide(
            unpacked_dir,
            source_num=args.source,
            position=current_position,
            verbose=args.verbose,
        )
        # Posisi berikutnya: setelah slide yang baru dibuat
        if current_position != "end":
            current_position = new_pos + 1

    # Tampilkan daftar slide setelah operasi
    slides_dir = get_slides_dir(unpacked_dir)
    slide_files = get_slide_files(slides_dir)
    print(f"\n📊 Total slide sekarang: {len(slide_files)}")
    for num, path in slide_files:
        size_kb = path.stat().st_size / 1024
        marker = " ← baru" if num == new_pos else ""
        print(f"   slide{num}.xml ({size_kb:.1f}KB){marker}")


if __name__ == "__main__":
    main()
