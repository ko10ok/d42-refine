import os

from setuptools import setup


def get_version() -> str:
    with open("d42_refine/version") as f:
        return f.read().strip() + os.environ.get("EXT_VERSION", "")


setup(version=get_version())
