VerusHash Module in C++
=======================

A native VerusHash module that supports VerusHash from V1 through V2.3.

Installation (requires Python 3.5+)
-----------------------------------

From the checkout, run `python -m pip install .` in the virtual environment
that runs ElectrumX. The wheel build needs a native compiler, Python
development headers, and Boost headers. pip installs the Python build
dependencies. The build downloads libsodium 1.0.22 from the [upstream release](https://github.com/jedisct1/libsodium/releases/tag/1.0.22-RELEASE) and checks the pinned SHA-256 before extraction.
On Unix it compiles the verified source with position-independent code and
links the static archive into the extension.

**On Windows (MSVC)**

   Note that this requires the user building `verushash` to have registry editing
   rights on the machine, to be able to run the `vcvarsall.bat` script.


Windows runtime requirements
----------------------------

On Windows, the Visual C++ 2015 redistributable packages are a runtime
requirement for this project. It can be found [here](https://www.microsoft.com/en-us/download/details.aspx?id=48145).

If you use the Anaconda python distribution, you may require the Visual Studio
runtime as a platform-dependent runtime requirement for you package:

```yaml
requirements:
  build:
    - python
    - setuptools
    - pybind11

  run:
   - python
   - vs2015_runtime  # [win]
```


Building the documentation
--------------------------

Documentation for the example project is generated using Sphinx. Sphinx has the
ability to automatically inspect the signatures and documentation strings in
the extension module to generate beautiful documentation in a variety formats.
The following command generates HTML-based reference documentation; for other
formats please refer to the Sphinx manual:

 - `cd verushashpy/docs`
 - `make html`

License
-------

pybind11 is provided under a BSD-style license that can be found in the LICENSE
file. By using, distributing, or contributing to this project, you agree to the
terms and conditions of this license.

Usage
-----

```python
import verushash as vh

# header is the complete serialized block header, including its solution.
raw_digest = vh.verushash_v2b2(header)
rpc_block_hash = raw_digest[::-1].hex()
```

The historical function name `verushash_v2b2` is also the ElectrumX entry
point for newer headers. It reads the solution version and applies the node's
PBaaS preheader commitment check. Solution versions 4 through 8 use v2.2,
and versions 9 and above use v2.3.

Testing
-------

With the extension installed, run `python3 tests/test_headers.py`. The fixtures
contain VRSC mainnet RPC headers, including the last v2.2 block (4,350,702),
the first v2.3 block and its child. Hashes in the mainnet fixture use RPC
display order. The synthetic header and writer fixtures use raw digest order
and were checked against VerusCoin revision `ae2cf3493`.

`tests/post_activation_blocks.json` contains ten VRSC mainnet headers sampled
from heights 4,350,703 through 4,351,277. Each record pairs a serialized header
with the block hash reported by the daemon. `tests/test_headers.py` checks
each hash through the installed Python binding.

On x86 Linux, `make -f tests/Makefile check` builds a standalone probe and
replays the fixtures on the portable and accelerated paths in separate
processes. Specify `BACKENDS=portable` to run only the portable checks. The probe
needs the native compiler, Boost headers, and libsodium development files.
Override `CPPFLAGS` or `LDLIBS` for dependencies installed in a custom prefix.

With ElectrumX installed in the same environment, run
`python3 tests/check_electrumx.py` to replay mainnet headers through its coin
selector and check the links across activation.

Run `python3 tests/benchmark_headers.py 8` and
`python3 tests/benchmark_headers.py 9` in separate processes to measure
the installed Python API on preloaded real headers. Each reports first-call
latency, median throughput over five runs, and p95 single-header latency.
For a compatibility comparison, run the version 8 benchmark against the old
and new installations on the same machine.
