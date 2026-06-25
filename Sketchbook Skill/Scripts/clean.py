#!/usr/bin/env python3
"""
clean.py — Bersihkan file orphan di folder unpacked setelah edit XML

File orphan terjadi ketika:
- Gambar dihapus dari slide tapi file media masih ada di ppt/media/
- Slide dihapus tapi relasi di presentation.xml.rels masih ada
- Entry [Content_Types].xml mengarah ke file yang sudah tidak ada

Usage:
    python scripts/clean.py unpacked/
    python scripts/clean.py unpacked/ --dry-run
    python scripts/clean.py unpacked/ --verbose

Options:
    --dry-run   Tampilkan apa yang akan dihapus tanpa benar-benar menghapus
    --verbose   Tampilkan detail setiap file yang diperiksa
"""

import argparse
import os
import re
import sys
from pathlib import Path
from lxml import etree


def parse_xml_safe(path: Path):
    """Parse XML, return None jika gagal."""
    try:
        parser = etree.XMLParser(remove_blank_text=False)
        return etree.parse(str(path), parser).getroot()
    except Exception as e:
        print(f"  ⚠️  Gagal parse {path.name}: {e}")
        return None


def write_xml(root: etree._Element, path: Path):
    tree = etree.ElementTree(root)
    tree.write(
        str(path),
        xml_declaration=True,
        encoding="UTF-8",
        standalone=True,
    )


def collect_referenced_media(unpacked_dir: Path, verbose: bool = False) -> set:
    """
    Kumpulkan semua file media yang masih direferensikan oleh slide manapun.
    Return: set nama file (bukan path lengkap), misal {'image1.png', 'image2.jpg'}
    """
    referenced = set()
    slides_dir = unpacked_dir / "ppt" / "slides"
    rels_dir = slides_dir / "_rels"

    if not rels_dir.exists():
        return referenced

    rel_ns = "http://schemas.openxmlformats.org/package/2006/relationships"

    for rels_file in rels_dir.glob("*.rels"):
        root = parse_xml_safe(rels_file)
        if root is None:
            continue

        for rel in root.findall(f"{{{rel_ns}}}Relationship"):
            target = rel.get("Target", "")
            if "../media/" in target:
                media_name = target.split("/")[-1]
                referenced.add(media_name)
                if verbose:
                    print(f"  📎 Referenced: {media_name} ← {rels_file.name}")

    # Juga cek rels di ppt/_rels/ (untuk media di level presentasi)
    ppt_rels_dir = unpacked_dir / "ppt" / "_rels"
    if ppt_rels_dir.exists():
        for rels_file in ppt_rels_dir.glob("*.rels"):
            root = parse_xml_safe(rels_file)
            if root is None:
                continue
            for rel in root.findall(f"{{{rel_ns}}}Relationship"):
                target = rel.get("Target", "")
                if "media/" in target:
                    media_name = target.split("/")[-1]
                    referenced.add(media_name)

    return referenced


def find_orphan_media(unpacked_dir: Path, verbose: bool = False) -> list:
    """Cari file media yang tidak direferensikan oleh slide manapun."""
    media_dir = unpacked_dir / "ppt" / "media"
    if not media_dir.exists():
        return []

    referenced = collect_referenced_media(unpacked_dir, verbose)
    orphans = []

    for media_file in media_dir.iterdir():
        if media_file.is_file():
            if media_file.name not in referenced:
                orphans.append(media_file)
                if verbose:
                    size_kb = media_file.stat().st_size / 1024
                    print(f"  🗑️  Orphan media: {media_file.name} ({size_kb:.1f}KB)")

    return orphans


def collect_registered_slides(unpacked_dir: Path, verbose: bool = False) -> set:
    """
    Kumpulkan semua slide yang terdaftar di presentation.xml.rels.
    Return: set nama file (misal {'slide1.xml', 'slide3.xml'})
    """
    registered = set()
    prs_rels = unpacked_dir / "ppt" / "_rels" / "presentation.xml.rels"

    if not prs_rels.exists():
        return registered

    rel_ns = "http://schemas.openxmlformats.org/package/2006/relationships"
    root = parse_xml_safe(prs_rels)
    if root is None:
        return registered

    for rel in root.findall(f"{{{rel_ns}}}Relationship"):
        rel_type = rel.get("Type", "")
        target = rel.get("Target", "")
        if "slide" in rel_type and target.startswith("slides/"):
            filename = target.split("/")[-1]
            registered.add(filename)
            if verbose:
                print(f"  📋 Registered slide: {filename}")

    return registered


def find_orphan_slide_rels(unpacked_dir: Path, verbose: bool = False) -> list:
    """
    Cari file .rels di slides/_rels/ yang slide-nya sudah tidak ada.
    Misal: slide5.xml.rels ada, tapi slide5.xml sudah dihapus.
    """
    slides_dir = unpacked_dir / "ppt" / "slides"
    rels_dir = slides_dir / "_rels"
    orphans = []

    if not rels_dir.exists():
        return orphans

    for rels_file in rels_dir.glob("*.rels"):
        # Nama rels: slide5.xml.rels → slide file: slide5.xml
        slide_name = rels_file.name.replace(".rels", "")
        slide_path = slides_dir / slide_name
        if not slide_path.exists():
            orphans.append(rels_file)
            if verbose:
                print(f"  🗑️  Orphan rels: {rels_file.name} (slide {slide_name} tidak ada)")

    return orphans


def find_orphan_presentation_rels(unpacked_dir: Path, verbose: bool = False) -> list:
    """
    Cari relasi di presentation.xml.rels yang mengarah ke slide tidak ada.
    Return: list tuple (rels_file, rel_element, target)
    """
    prs_rels_path = unpacked_dir / "ppt" / "_rels" / "presentation.xml.rels"
    slides_dir = unpacked_dir / "ppt" / "slides"
    orphan_rels = []

    if not prs_rels_path.exists():
        return orphan_rels

    rel_ns = "http://schemas.openxmlformats.org/package/2006/relationships"
    root = parse_xml_safe(prs_rels_path)
    if root is None:
        return orphan_rels

    for rel in root.findall(f"{{{rel_ns}}}Relationship"):
        rel_type = rel.get("Type", "")
        target = rel.get("Target", "")
        if "slide" in rel_type and target.startswith("slides/"):
            filename = target.split("/")[-1]
            slide_path = slides_dir / filename
            if not slide_path.exists():
                orphan_rels.append((prs_rels_path, rel, target))
                if verbose:
                    print(f"  🗑️  Orphan prs rel: {target} (file tidak ada)")

    return orphan_rels


def find_orphan_content_types(unpacked_dir: Path, verbose: bool = False) -> list:
    """
    Cari entry di [Content_Types].xml yang mengarah ke file tidak ada.
    Return: list elemen XML yang orphan.
    """
    ct_path = unpacked_dir / "[Content_Types].xml"
    orphans = []

    if not ct_path.exists():
        return orphans

    ct_ns = "http://schemas.openxmlformats.org/package/2006/content-types"
    root = parse_xml_safe(ct_path)
    if root is None:
        return orphans

    for override in root.findall(f"{{{ct_ns}}}Override"):
        part_name = override.get("PartName", "")
        # PartName dimulai dengan "/" — hapus untuk jadi path relatif
        rel_path = part_name.lstrip("/")
        file_path = unpacked_dir / rel_path

        if not file_path.exists():
            orphans.append((ct_path, override, part_name))
            if verbose:
                print(f"  🗑️  Orphan CT: {part_name} (file tidak ada)")

    return orphans


def find_orphan_sldid(unpacked_dir: Path, verbose: bool = False) -> list:
    """
    Cari sldId di presentation.xml yang rId-nya tidak ada di presentation.xml.rels.
    Return: list elemen sldId yang orphan.
    """
    prs_path = unpacked_dir / "ppt" / "presentation.xml"
    prs_rels_path = unpacked_dir / "ppt" / "_rels" / "presentation.xml.rels"
    orphans = []

    if not prs_path.exists() or not prs_rels_path.exists():
        return orphans

    p_ns = "http://schemas.openxmlformats.org/presentationml/2006/main"
    r_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    rel_ns = "http://schemas.openxmlformats.org/package/2006/relationships"

    # Kumpulkan semua rId yang valid dari rels
    rels_root = parse_xml_safe(prs_rels_path)
    valid_rids = set()
    if rels_root is not None:
        for rel in rels_root.findall(f"{{{rel_ns}}}Relationship"):
            valid_rids.add(rel.get("Id"))

    # Cek sldId di presentation.xml
    prs_root = parse_xml_safe(prs_path)
    if prs_root is None:
        return orphans

    sld_id_lst = prs_root.find(f"{{{p_ns}}}sldIdLst")
    if sld_id_lst is None:
        return orphans

    for sld in sld_id_lst.findall(f"{{{p_ns}}}sldId"):
        rid = sld.get(f"{{{r_ns}}}id")
        if rid and rid not in valid_rids:
            orphans.append((prs_path, sld_id_lst, sld, rid))
            if verbose:
                print(f"  🗑️  Orphan sldId: rId={rid} tidak ada di rels")

    return orphans


def clean(unpacked_dir: str, dry_run: bool = False, verbose: bool = False):
    unpacked_dir = Path(unpacked_dir)

    if not unpacked_dir.exists():
        print(f"❌ Folder tidak ditemukan: {unpacked_dir}")
        sys.exit(1)

    print(f"🔍 Scanning: {unpacked_dir}/")
    print(f"   Mode: {'DRY RUN (tidak ada yang dihapus)' if dry_run else 'LIVE'}\n")

    total_removed = 0
    total_size_freed = 0

    # --- 1. Orphan media files ---
    print("[ 1/5 ] Cek orphan media files...")
    orphan_media = find_orphan_media(unpacked_dir, verbose)
    if orphan_media:
        for f in orphan_media:
            size = f.stat().st_size
            total_size_freed += size
            print(f"  {'[DRY]' if dry_run else '[DEL]'} {f.relative_to(unpacked_dir)} ({size/1024:.1f}KB)")
            if not dry_run:
                f.unlink()
                total_removed += 1
    else:
        print("  ✅ Tidak ada orphan media")

    # --- 2. Orphan slide rels ---
    print("\n[ 2/5 ] Cek orphan slide .rels files...")
    orphan_rels = find_orphan_slide_rels(unpacked_dir, verbose)
    if orphan_rels:
        for f in orphan_rels:
            print(f"  {'[DRY]' if dry_run else '[DEL]'} {f.relative_to(unpacked_dir)}")
            if not dry_run:
                f.unlink()
                total_removed += 1
    else:
        print("  ✅ Tidak ada orphan slide rels")

    # --- 3. Orphan presentation.xml.rels entries ---
    print("\n[ 3/5 ] Cek orphan entries di presentation.xml.rels...")
    orphan_prs_rels = find_orphan_presentation_rels(unpacked_dir, verbose)
    if orphan_prs_rels:
        prs_rels_path = unpacked_dir / "ppt" / "_rels" / "presentation.xml.rels"
        rel_ns = "http://schemas.openxmlformats.org/package/2006/relationships"
        root = parse_xml_safe(prs_rels_path)
        if root is not None:
            for _, rel_elem, target in orphan_prs_rels:
                print(f"  {'[DRY]' if dry_run else '[REM]'} Relasi: {target}")
                if not dry_run:
                    root.remove(rel_elem)
                    total_removed += 1
            if not dry_run:
                write_xml(root, prs_rels_path)
    else:
        print("  ✅ Tidak ada orphan presentation rels")

    # --- 4. Orphan [Content_Types].xml entries ---
    print("\n[ 4/5 ] Cek orphan entries di [Content_Types].xml...")
    orphan_ct = find_orphan_content_types(unpacked_dir, verbose)
    if orphan_ct:
        ct_path = unpacked_dir / "[Content_Types].xml"
        ct_ns = "http://schemas.openxmlformats.org/package/2006/content-types"
        root = parse_xml_safe(ct_path)
        if root is not None:
            for _, elem, part_name in orphan_ct:
                print(f"  {'[DRY]' if dry_run else '[REM]'} PartName: {part_name}")
                if not dry_run:
                    root.remove(elem)
                    total_removed += 1
            if not dry_run:
                write_xml(root, ct_path)
    else:
        print("  ✅ Tidak ada orphan Content_Types")

    # --- 5. Orphan sldId di presentation.xml ---
    print("\n[ 5/5 ] Cek orphan sldId di presentation.xml...")
    orphan_sldid = find_orphan_sldid(unpacked_dir, verbose)
    if orphan_sldid:
        prs_path = unpacked_dir / "ppt" / "presentation.xml"
        root = parse_xml_safe(prs_path)
        if root is not None:
            p_ns = "http://schemas.openxmlformats.org/presentationml/2006/main"
            sld_id_lst = root.find(f"{{{p_ns}}}sldIdLst")
            if sld_id_lst is not None:
                for _, _, sld_elem, rid in orphan_sldid:
                    print(f"  {'[DRY]' if dry_run else '[REM]'} sldId rId={rid}")
                    if not dry_run:
                        sld_id_lst.remove(sld_elem)
                        total_removed += 1
                if not dry_run:
                    write_xml(root, prs_path)
    else:
        print("  ✅ Tidak ada orphan sldId")

    # --- Ringkasan ---
    print(f"\n{'='*50}")
    if dry_run:
        total_issues = (
            len(orphan_media) + len(orphan_rels) +
            len(orphan_prs_rels) + len(orphan_ct) + len(orphan_sldid)
        )
        if total_issues > 0:
            print(f"⚠️  DRY RUN: {total_issues} item orphan ditemukan")
            print(f"   Jalankan tanpa --dry-run untuk membersihkan")
            if total_size_freed > 0:
                print(f"   Estimasi ruang yang dibebaskan: {total_size_freed/1024:.1f}KB")
        else:
            print(f"✅ DRY RUN: Tidak ada orphan ditemukan — folder bersih")
    else:
        if total_removed > 0:
            freed_str = f", {total_size_freed/1024:.1f}KB dibebaskan" if total_size_freed > 0 else ""
            print(f"✅ Selesai: {total_removed} orphan dihapus{freed_str}")
        else:
            print(f"✅ Selesai: Tidak ada orphan — folder sudah bersih")

    print(f"\n💡 Lanjutkan dengan:")
    print(f"   python scripts/office/pack.py {unpacked_dir}/ output.pptx --original input.pptx")


def main():
    parser = argparse.ArgumentParser(
        description="Bersihkan file orphan di folder unpacked setelah edit XML",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Yang dibersihkan:
  1. File media (gambar) yang tidak direferensikan slide manapun
  2. File .rels di slides/_rels/ yang slide-nya sudah tidak ada
  3. Entri di presentation.xml.rels yang mengarah ke slide tidak ada
  4. Entri di [Content_Types].xml yang mengarah ke file tidak ada
  5. sldId di presentation.xml yang rId-nya tidak valid

Contoh:
  # Cek dulu apa yang akan dihapus
  python scripts/clean.py unpacked/ --dry-run

  # Bersihkan dengan verbose
  python scripts/clean.py unpacked/ --verbose

  # Bersihkan langsung
  python scripts/clean.py unpacked/
        """
    )
    parser.add_argument("unpacked_dir", help="Folder hasil unpack.py")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Tampilkan apa yang akan dihapus tanpa benar-benar menghapus",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Tampilkan detail setiap file yang diperiksa",
    )

    args = parser.parse_args()
    clean(args.unpacked_dir, dry_run=args.dry_run, verbose=args.verbose)


if __name__ == "__main__":
    main()
