import gzip
import os
import shutil

INPUT_DIR = "renders"
OUTPUT_DIR = "renders_zipped"

os.makedirs(OUTPUT_DIR, exist_ok=True)

for filename in os.listdir(INPUT_DIR):
    in_path = os.path.join(INPUT_DIR, filename)

    # skip non-files
    if not os.path.isfile(in_path):
        continue

    # output name: e.g. image1.png → image1.png.gz
    out_path = os.path.join(OUTPUT_DIR, filename + ".gz")

    with open(in_path, "rb") as f_in:
        with gzip.open(out_path, "wb", compresslevel=9) as f_out:
            shutil.copyfileobj(f_in, f_out)

    print(f"GZIPPED: {filename} → {filename}.gz")