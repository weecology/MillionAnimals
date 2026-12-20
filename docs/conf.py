# Configuration file for the Sphinx documentation builder.
import os
import sys

curr_path = os.path.dirname(os.path.abspath(os.path.expanduser(__file__)))
sys.path.insert(0, os.path.join(curr_path, ".."))
sys.path.insert(0, os.path.abspath("../src"))
sys.path.insert(0, os.path.join(curr_path, "scripts"))

from millionanimals.version import __version__

# Regenerate the dataset tracking page, the per-source sections of datasets.md and the
# leaderboard tables from the committed records, so every build is current.
import build_pages

build_pages.main()

project = 'MillionAnimals'
copyright = '2024, Ben Weinstein'
author = 'Ben Weinstein'
release = __version__

master_doc = 'index'
extensions = [
    'sphinx.ext.autodoc',
    'sphinx.ext.napoleon',
    'sphinx.ext.viewcode',
    'sphinx_design',
    'myst_parser',
]
myst_enable_extensions = ['colon_fence', 'html_image']
templates_path = ['_templates']
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store', 'scripts', 'examples']
html_theme = 'furo'
html_static_path = ['_static']
html_css_files = ['millionanimals.css']
source_suffix = {
    '.rst': 'restructuredtext',
    '.md': 'markdown',
}
