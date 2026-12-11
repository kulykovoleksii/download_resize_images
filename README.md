# Download and resize images

This script downloads images listed in a CSV file and converts each one to a
560x399 JPEG. It keeps the original image and saves the resized copy separately.

## Installation

Python 3.9 or newer is required. Install the dependencies with:

```bash
python3 -m pip install Pillow requests
```

## CSV format

The CSV file should use a semicolon (`;`) as the separator. Put the image URL in
the last column of every row:

```text
Product name;Price;Image URL
Green shaker;$12.80;https://example.com/shaker.png
Night serum;$60.15;https://example.com/serum.jpg
```

By default, the script reads `import.csv`. If the CSV has a header, pass
`--has-header` so the first row is skipped.

## Running the script

Process the default `import.csv` file:

```bash
python3 download_resize_images.py
```

You can also use the Makefile:

```bash
make install
make test
make run
make lint
make clean
```

Process another CSV file:

```bash
python3 download_resize_images.py products.csv
```

Skip a header and choose custom output folders:

```bash
python3 download_resize_images.py products.csv --has-header --source originals --target resized
```

The script creates `source/` and `target/` automatically. With the default
settings:

- original images are saved in `source/`
- resized images are saved in `target/`
- download and processing errors are added to `error.log`

Output files are named `car_1.jpg`, `car_2.jpg`, and so on.