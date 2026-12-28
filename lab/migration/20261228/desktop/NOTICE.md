# Third-party components (preview)
Application code is supplied as editable Python files. Keep components and their notices together.
* CPython 3.12.10 embeddable x64 (Windows) — Python Software Foundation license, runtime/LICENSE.txt. https://www.python.org/downloads/release/python-31210/
* Qt 6.8.3, Qt for Python / Shiboken 6.8.3 — dynamically loaded, LGPLv3. See legal/LGPL-3 and legal/GPL-3. The libraries can be replaced with compatible builds for modification and debugging. Corresponding source archives at https://download.qt.io/archive/qt/6.8/6.8.3/single/ and https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.8.3-src/ . https://code.qt.io/cgit/pyside/pyside-setup.git/tag/?h=v6.8.3
* NumPy 2.2.6 — BSD, bundled libraries and notices in numpy-*.dist-info. https://numpy.org/
* Tesserocr 2.13.0 (MIT) https://github.com/sirfz/tesserocr and Tesseract OCR (Apache 2.0) https://github.com/tesseract-ocr/tesseract . Leptonica and runtime dependencies as shipped in the wheel.
* Japanese and English recognition data from https://github.com/tesseract-ocr/tessdata_fast (Apache 2.0, see tessdata/LICENSE).
* Windows runtime uses the DLLs from the CPython and PySide6 distributions. Original distribution metadata included. Only selected Qt modules and plugins are shipped.
