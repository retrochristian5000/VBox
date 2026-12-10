# Experimental Unicorn dependency

Unicorn is an independent CPU emulation project. The fork pins its source as
a Git submodule in `src/libs/unicorn` for cross-architecture development.
Normal VirtualBox builds do not build, link, or package Unicorn.

## Standalone validation

From the repository root, initialize the pinned dependency and build its
upstream x86 tests with CMake and a native host compiler:

```sh
git submodule update --init -- src/libs/unicorn
cmake -S src/libs/unicorn -B out/unicorn-x86 -DUNICORN_ARCH=x86 -DUNICORN_BUILD_TESTS=ON -DUNICORN_INSTALL=OFF -DBUILD_SHARED_LIBS=OFF
cmake --build out/unicorn-x86 --config Release
ctest --test-dir out/unicorn-x86 -C Release --output-on-failure
```

On an Arm64 host, the compiler must generate native Arm64 code; the
`UNICORN_ARCH=x86` option selects the emulated instruction set, not the
compiler target. Use a separate build directory for each host ABI. The
standalone tests do not prove that an x86 virtual machine can boot.

## Integration boundary

Keep native virtualization (HM/NEM) and the existing instruction emulation
manager (IEM) unchanged. Before enabling any new execution backend, evaluate
the existing x86 VMM build on Arm64 and establish a single owner for guest
CPU state, memory translations, I/O and interrupt delivery. Validate 16-, 32-
and 64-bit guest modes independently, including privilege transitions,
exceptions, timers and saved-state behavior. Never advertise a guest
architecture solely because Unicorn can execute its instructions.

Unicorn declares GPLv2 licensing; the VirtualBox base platform is primarily
GPLv3. The submodule is a source reference, not permission to combine or
redistribute the projects as one work. Do not link Unicorn into VBoxVMM or
ship combined binaries until the applicable licenses and permissions have
been reviewed. A standalone test is not a determination of compatibility
for a future backend.

## IEM integration audit

The current tree already separates host execution from the guest ISA:

- `Config.kmk`: `VBOX_WITH_IEM_RECOMPILER` and
  `VBOX_WITH_IEM_NATIVE_RECOMPILER` are enabled for arm64; the GUI
  exposure gate `VBOX_WITH_X86_ON_ARM_ENABLED` has an empty platform list.
  Do not enable this gate as a substitute for validating the full VM.
- `src/VBox/VMM/Makefile.kmk`: `VBoxVMM` defines
  `VBOX_VMM_TARGET_X86` and selects `IEMAllAImpl-x86-arm64.S` on arm64
  hosts. The existing x86 interpreter, threaded recompiler and native
  recompiler are not missing merely because the host is Arm.
- `src/VBox/VMM/VMMR3/EMR3.cpp`: `EMR3Init` defaults
  `IemExecutesAll` to true for mismatched host and guest ISAs;
  `emR3RecompilerExecute` selects `IEMExecRecompiler` or
  `IEMExecLots`. This is the future execution-engine selection point.
- `src/VBox/VMM/VMMAll/IEMAll.cpp`: `IEMExecLots` owns the interpreter
  loop, pending traps, instruction accounting and instruction-boundary
  handling. Do not insert an unconditional Unicorn call into this loop.
- `include/VBox/vmm/iem.h`: the public-to-VMM execution interfaces return
  strict VBox status codes; any future backend must preserve that contract.

### Standalone instruction checks

The independent `src/VBox/VMM/testcase/tstIEMUnicorn.py` exercises a fixed
MOV/ADD sequence in x86 16-, 32- and 64-bit modes, checking the accumulator,
instruction pointer and defined arithmetic flags against known results.
It neither imports nor links VirtualBox code and is not a replacement for
the existing `tstIEMAImpl` or `tstIEMCheckMc` tests.

Build a shared Unicorn library in a fresh directory to run the Python checks
using the bindings in the pinned checkout (Python 3):

```sh
cmake -S src/libs/unicorn -B out/unicorn-x86-shared -DUNICORN_ARCH=x86 -DBUILD_SHARED_LIBS=ON -DUNICORN_BUILD_TESTS=ON -DUNICORN_INSTALL=OFF
cmake --build out/unicorn-x86-shared --config Release
ctest --test-dir out/unicorn-x86-shared -C Release --output-on-failure
PYTHONPATH="$PWD/src/libs/unicorn/bindings/python" LIBUNICORN_PATH="$PWD/out/unicorn-x86-shared" python3 src/VBox/VMM/testcase/tstIEMUnicorn.py
```

The last command assumes a Unix shell and a single-config CMake generator.
For multi-config generators, point `LIBUNICORN_PATH` at the directory
containing the built shared library. Check the selected library path if
other Unicorn installations are present; the upstream loader can fall back
to them. Run on both amd64 and arm64 hosts; the guest mode is independent of
the host ABI. The test is an instruction-level reference, not a direct IEM
differential comparison or a guest boot test.

### Future execution backend requirements

Keep CPUM authoritative for architectural state and PGM authoritative for
guest memory. Define explicit register and flags synchronization, bounded
execution and instruction counting, interrupt and exception ownership,
MMIO and port I/O delegation, translation invalidation, and strict status
mapping before introducing a Ring-3 execution engine. Do not retry an
instruction in IEM after Unicorn has committed side effects. Unsupported
guest architectures need their own CPU context, platform devices, firmware,
and saved-state definitions; an instruction decoder alone is insufficient.

Until licensing compatibility and runtime contracts are established, keep
Unicorn outside the normal kBuild and VBoxVMM link paths.

## References

- [Unicorn release 2.1.4](https://github.com/unicorn-engine/unicorn/releases/tag/2.1.4)
- [Unicorn license](https://github.com/unicorn-engine/unicorn/blob/2.1.4/COPYING)
- [VirtualBox license](../COPYING)
- [VirtualBox host and guest support](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/installation.html)
