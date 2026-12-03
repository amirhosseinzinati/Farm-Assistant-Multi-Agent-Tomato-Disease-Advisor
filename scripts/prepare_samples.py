"""Pick one demo image per class from a local PlantVillage copy.

    python scripts/prepare_samples.py --src /path/to/PlantVillage

Copies up to --per-class images named <class_label>.jpg into data/sample_images/
(the name lets the UI show the Persian disease name), and writes a blurred copy of one of
them (`blurry_demo.jpg`) which is a good candidate to trigger the human-in-the-loop path.
"""
import argparse
import shutil
from pathlib import Path

from PIL import Image, ImageFilter

LABELS = [
    "Tomato_Bacterial_spot", "Tomato_Early_blight", "Tomato_Late_blight", "Tomato_Leaf_Mold",
    "Tomato_Septoria_leaf_spot", "Tomato_Spider_mites_Two_spotted_spider_mite",
    "Tomato__Target_Spot", "Tomato__Tomato_YellowLeaf__Curl_Virus",
    "Tomato__Tomato_mosaic_virus", "Tomato_healthy",
]
EXT = {".jpg", ".jpeg", ".png"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, type=Path, help="PlantVillage folder (class sub-folders or flat files)")
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1] / "data" / "sample_images")
    ap.add_argument("--blur-radius", type=float, default=8.0)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    files = [p for p in args.src.rglob("*") if p.suffix.lower() in EXT]
    first_copy = None
    for label in LABELS:
        # the class label appears in the folder name or in the file name
        match = next((p for p in files if label in p.as_posix()), None)
        if match is None:
            print(f"[skip] no image found for {label}")
            continue
        dest = args.out / f"{label}{match.suffix.lower()}"
        shutil.copy(match, dest)
        first_copy = first_copy or dest
        print(f"[ok]   {dest.name}  <-  {match}")

    if first_copy:
        blurry = Image.open(first_copy).convert("RGB").filter(ImageFilter.GaussianBlur(args.blur_radius))
        blurry.save(args.out / "blurry_demo.jpg")
        print("[ok]   blurry_demo.jpg  (low-quality demo; confidence may fall below the threshold)")


if __name__ == "__main__":
    main()
