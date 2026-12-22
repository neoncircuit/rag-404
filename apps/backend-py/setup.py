from setuptools import find_namespace_packages, setup

setup(
    name="rag-offline",
    version="1.0.0",
    packages=find_namespace_packages(include=["api", "src", "src.*", "config", "tests", "tests.*"]),
    python_requires=">=3.10",
    description="Privacy-first offline RAG system for professionals",
    author="rag-404",
    extras_require={
        # Optional local OCR (Tesseract via ocrmypdf). Requires system Tesseract.
        # Not installed by default — see docs/setup_guide.md and requirements-ocr.txt.
        "ocr": ["ocrmypdf>=15.0.0"],
    },
    entry_points={
        "console_scripts": [
            "rag-app=src.app.streamlit_app:main",
        ],
    },
)
