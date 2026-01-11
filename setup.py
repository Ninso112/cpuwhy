"""
Setup configuration for cpuwhy package.
"""

from setuptools import setup, find_packages

with open('README.md', 'r', encoding='utf-8') as f:
    long_description = f.read()

setup(
    name='cpuwhy',
    version='0.1.0',
    description='A Linux CLI tool that explains why your CPU is busy',
    long_description=long_description,
    long_description_content_type='text/markdown',
    author='cpuwhy developers',
    url='https://github.com/yourusername/cpuwhy',
    packages=find_packages(),
    python_requires='>=3.6',
    classifiers=[
        'Development Status :: 4 - Beta',
        'Environment :: Console',
        'Intended Audience :: System Administrators',
        'Intended Audience :: Developers',
        'License :: OSI Approved :: GNU General Public License v3 (GPLv3)',
        'Operating System :: POSIX :: Linux',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.6',
        'Programming Language :: Python :: 3.7',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Topic :: System :: Monitoring',
        'Topic :: System :: Systems Administration',
    ],
    entry_points={
        'console_scripts': [
            'cpuwhy=cpuwhy.__main__:main',
        ],
    },
    zip_safe=False,
)
