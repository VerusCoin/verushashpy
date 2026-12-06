from setuptools import setup, Extension
from setuptools.command.build_ext import build_ext
import os
import platform
import shutil
import tarfile
import tempfile
import zipfile
from pathlib import Path
from urllib.request import urlopen
import setuptools
import sys
from subprocess import check_call
from hashlib import sha256

__version__ = '0.0.5'
SODIUM_VERSION = '1.0.22'


class get_pybind_include(object):
    """Helper class to determine the pybind11 include path

    The purpose of this class is to postpone importing pybind11
    until it is actually installed, so that the ``get_include()``
    method can be invoked. """

    def __str__(self):
        import pybind11
        return pybind11.get_include()


def verify_sha256sum(file_path, expected_sha256):
    with open(file_path, 'rb') as f:
        file_hash = sha256()
        chunk = f.read(8192)
        while chunk:
            file_hash.update(chunk)
            chunk = f.read(8192)

    return file_hash.hexdigest() == expected_sha256


def fetch_archive(directory, filename, expected_sha256):
    archive = directory / filename
    if archive.is_file() and verify_sha256sum(archive, expected_sha256):
        return archive
    url = f'https://github.com/jedisct1/libsodium/releases/download/{SODIUM_VERSION}-RELEASE/{filename}'
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as tmp:
        partial = Path(tmp.name)
    try:
        with urlopen(url, timeout=60) as response, partial.open('wb') as output:
            shutil.copyfileobj(response, output)
        if not verify_sha256sum(partial, expected_sha256):
            raise ValueError(f'SHA-256 mismatch for {url}, expected {expected_sha256}')
        partial.replace(archive)
        return archive
    finally:
        if partial.exists():
            partial.unlink()


def build_libsodium(directory):
    directory.mkdir(parents=True, exist_ok=True)
    if platform.system() == "Windows":
        archive = fetch_archive(directory, f'libsodium-{SODIUM_VERSION}-msvc.zip',
                                '3e03a726fac4bc09cb61d8f29d658ef7a5eca0811de59082130414f7ca2e4279')
        with zipfile.ZipFile(archive) as bundle:
            bundle.extractall(directory)
        arch = 'x64' if sys.maxsize > 2**32 else 'Win32'
        libraries = sorted(directory.glob(f'**/{arch}/Release/v*/static/libsodium.lib'))
        if not libraries:
            raise RuntimeError(f'Missing {arch} static library in {archive.name}')
        include = next(directory.rglob('sodium.h')).parent
        return include, libraries[-1]

    archive = fetch_archive(directory, f'libsodium-{SODIUM_VERSION}.tar.gz',
                            'adbdd8f16149e81ac6078a03aca6fc03b592b89ef7b5ed83841c086191be3349')
    with tarfile.open(archive) as bundle:
        bundle.extractall(directory)
    source = directory / f'libsodium-{SODIUM_VERSION}'
    prefix = directory / 'install'
    check_call(['./configure', '--enable-static', '--disable-shared', '--with-pic',
                f'--prefix={prefix}'], cwd=source)
    check_call(['make'], cwd=source)
    check_call(['make', 'install'], cwd=source)
    return prefix / 'include', prefix / 'lib' / 'libsodium.a'


ext_modules = [
    Extension(
        'verushash',
        sorted(['src/compat/glibc_compat.cpp',
                'src/compat/glibc_sanity.cpp',
                'src/compat/glibcxx_sanity.cpp',
                'src/compat/strnlen.cpp',
                'src/crypto/haraka.c',
                'src/crypto/haraka_portable.c',
                'src/crypto/ripemd160.cpp',
                'src/crypto/sha256.cpp',
                'src/crypto/uint256.cpp',
                'src/crypto/utilstrencodings.cpp',
                'src/crypto/verus_hash.cpp',
                'src/crypto/verus_clhash.cpp',
                'src/crypto/verus_clhash_portable.cpp',
                'src/support/cleanse.cpp',
                'src/blockhash.cpp',
                'src/solutiondata.cpp',
                'src/main.cpp']),
        include_dirs=[
            # Path to pybind11 headers
            get_pybind_include(),
            'src/include',
            'src',
        ],
        define_macros=[('VERSION_INFO', __version__)],
    ),
]


# cf http://bugs.python.org/issue26689
def has_flag(compiler, flagname):
    """Return a boolean indicating whether a flag name is supported on
    the specified compiler.
    """
    import tempfile
    with tempfile.NamedTemporaryFile('w', suffix='.cpp', delete=False) as f:
        f.write('int main (int argc, char **argv) { return 0; }')
        fname = f.name
        try:
            compiler.compile([fname], extra_postargs=[flagname])
        except setuptools.distutils.errors.CompileError:
            return False
        finally:
            try:
                os.remove(fname)
            except OSError:
                pass
    return True


def cpp_flag(compiler):
    """Return the -std=c++[11/14/17] compiler flag.

    The newer version is preferred over c++11 (when it is available).
    """
    flags = ['-std=c++17', '-std=c++14', '-std=c++11']

    for flag in flags:
        if has_flag(compiler, flag):
            return flag
    raise RuntimeError('Unsupported compiler -- at least C++11 support '
                       'is needed!')


class BuildExt(build_ext):
    """A custom build extension for adding compiler-specific options."""
    c_opts = {
        'msvc': ['/EHsc'],
        'unix': ['-Wl,--whole-archive',
                 '-fPIC',
                 '-fexceptions',
                 '-O3',
                 '-march=native',
                 '-fno-strict-aliasing',
                 '-Wno-reorder',
                 '-g'],
    }
    l_opts = {
        'msvc': [],
        'unix': [],
    }

    if sys.platform == 'darwin':
        darwin_opts = ['-stdlib=libc++', '-mmacosx-version-min=10.7']
        c_opts['unix'] += darwin_opts
        l_opts['unix'] += darwin_opts

    def build_extensions(self):
        include, library = build_libsodium(Path(self.build_temp).resolve() / f'sodium-{SODIUM_VERSION}')
        if '-Wstrict-prototypes' in getattr(self.compiler, 'compiler_so', []):
            self.compiler.compiler_so.remove('-Wstrict-prototypes')
        ct = self.compiler.compiler_type
        opts = self.c_opts.get(ct, [])
        link_opts = self.l_opts.get(ct, [])
        if ct == 'unix':
            opts.append(cpp_flag(self.compiler))
            if has_flag(self.compiler, '-fvisibility=hidden'):
                opts.append('-fvisibility=hidden')
        for ext in self.extensions:
            ext.define_macros = [('VERSION_INFO', '"{}"'.format(self.distribution.get_version()))]
            ext.include_dirs.insert(0, str(include))
            ext.extra_objects.append(str(library))
            ext.depends.append(str(library))
            if ct == 'msvc':
                ext.define_macros.append(('SODIUM_STATIC', '1'))
            ext.extra_compile_args = opts
            ext.extra_link_args = link_opts
        build_ext.build_extensions(self)


setup(
    name='verushash',
    version=__version__,
    author='Michael Toutonghi',
    author_email='',
    url='https://github.com/miketout/verushashpy',
    description='Native Verus Hash module for Python',
    long_description='A Verus Hash module supporting VerusHash 1.0 - 2.3, written in C++',
    ext_modules=ext_modules,
    cmdclass={'build_ext': BuildExt},
    zip_safe=False,
)