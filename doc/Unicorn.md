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

## References

- [Unicorn release 2.1.4](https://github.com/unicorn-engine/unicorn/releases/tag/2.1.4)
- [Unicorn license](https://github.com/unicorn-engine/unicorn/blob/2.1.4/COPYING)
- [VirtualBox license](../COPYING)
- [VirtualBox host and guest support](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/installation.html)
