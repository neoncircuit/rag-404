from setuptools import setup, find_packages

setup(
    name="rag-offline",
    version="1.0.0",
    packages=find_packages(),
    python_requires=">=3.10",
    description="Privacy-first offline RAG system for professionals",
    author="rag-404",
    entry_points={
        "console_scripts": [
            "rag-app=src.app.streamlit_app:main",
        ],
    },
)
