from pathlib import Path
from setuptools import setup, find_namespace_packages

root = Path(__file__).parent
assets = ['README.md','tests/TEST.md']+[str(p.relative_to(root/'cli_anything/papercard')) for sub in ['resources','skills']
          for p in (root/'cli_anything/papercard'/sub).rglob('*') if p.is_file() and '__pycache__' not in str(p)]
setup(name='cli-anything-papercard', version='1.0.0',
      description='Readable Chinese paper cards with original figures and direct Sonnet generation',
      url='https://github.com/YifanLiu-AI/cli-anything-papercard',
      license='MIT', license_files=['LICENSE'],
      packages=find_namespace_packages(include=['cli_anything.*'],exclude=['*.resources','*.resources.*','*.skills','*.skills.*']),
      package_data={'cli_anything.papercard':assets},
      python_requires='>=3.11',
      install_requires=['click>=8.1','requests>=2.31','beautifulsoup4>=4.12','markdown-it-py>=3','prompt-toolkit>=3','Pillow>=10','playwright>=1.48'],
      extras_require={'test':['pytest>=8']},
      entry_points={'console_scripts':['cli-anything-papercard=cli_anything.papercard.papercard_cli:entrypoint']})
