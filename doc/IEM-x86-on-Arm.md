# Experimental x86 guests on Arm64 using VirtualBox IEM

Use the existing VirtualBox software execution engines before attempting to
integrate another CPU emulator. This is an experimental development path,
not a claim of supported x86 guests on Arm64 or a change to shipped defaults.
Unicorn is not needed for any of the steps below.

## Existing implementation

- [Config.kmk](../Config.kmk) enables the IEM threaded and native x86
  recompilers on arm64 builds. The compile-time x86-on-Arm exposure gate
  remains disabled by default.
- [VMM makefile](../src/VBox/VMM/Makefile.kmk) builds the x86 `VBoxVMM`
  separately from `VBoxVMMArm`, with arm64 assembly helpers for the x86
  target.
- [MachineImpl.cpp](../src/VBox/Main/src-server/MachineImpl.cpp) and
  [ConsoleImpl.cpp](../src/VBox/Main/src-client/ConsoleImpl.cpp) already
  recognize the global extra-data opt-in `VBoxInternal2/EnableX86OnArm`.
  The latter selects `VBoxVMM` for an x86 guest.
- [ConsoleImplConfigX86.cpp](../src/VBox/Main/src-client/ConsoleImplConfigX86.cpp)
  maps interpreter/recompiler settings to IEM execution, disables NEM
  fallback for these explicit engine choices, and enables IEM fallback.
- [EMR3.cpp](../src/VBox/VMM/VMMR3/EMR3.cpp) selects IEM execution for
  mismatched host and guest architectures; the existing recompiler is
  selected by `IemRecompiled`.
- [IEMR3.cpp](../src/VBox/VMM/VMMR3/IEMR3.cpp) documents the
  `NativeRecompileAtUsedCount` setting (default 16, zero disables native
  recompilation). This provides a way to distinguish threaded execution
  from host-native code generation without rebuilding.

## Controlled bring-up on an Arm64 host

Use VBoxManage and VBoxSVC from the same fork build. Do not mix installed
binaries from a different VirtualBox version. Use a disposable new VM with
no existing disks, saved state, shared folders or other host resources.
Do not change a production VM or its CPU profile to perform these tests.

First record the existing global value (the opt-in affects all VMs in
that VirtualBox configuration):

```sh
VBoxManage getextradata global VBoxInternal2/EnableX86OnArm
VBoxManage setextradata global VBoxInternal2/EnableX86OnArm 1
```

Create a new explicitly x86 VM, using a unique name (the commands below
assume that name does not exist):

```sh
VBoxManage createvm --name WHP-IEM-x86-test --platform-architecture x86 --register
VBoxManage modifyvm WHP-IEM-x86-test --cpus 1 --memory 128 --firmware bios --vm-execution-engine interpreter
VBoxManage startvm WHP-IEM-x86-test --type headless
```

A firmware screen or a no-boot-medium message is a useful first milestone
for an empty VM, not proof that an operating system boots. Inspect
`VBox.log` for the selected VMM/engine, IEM initialization, first error,
and whether CPUM/PGM/device initialization completed. Stop the disposable
VM before changing any settings.

Compare these three configurations on the same build and guest setup:

| Stage | Engine setting | Native recompilation threshold |
| --- | --- | --- |
| 1 | interpreter | not used |
| 2 | recompiler | 0 (threaded only) |
| 3 | recompiler | unset (default 16) |

For stage 2, with the VM fully powered off:

```sh
VBoxManage modifyvm WHP-IEM-x86-test --vm-execution-engine recompiler
VBoxManage setextradata WHP-IEM-x86-test VBoxInternal/IEM/NativeRecompileAtUsedCount 0
VBoxManage startvm WHP-IEM-x86-test --type headless
```

For stage 3, power off the test VM again and remove that per-VM override:

```sh
VBoxManage setextradata WHP-IEM-x86-test VBoxInternal/IEM/NativeRecompileAtUsedCount
VBoxManage startvm WHP-IEM-x86-test --type headless
```

The [CFGM overlay implementation](../src/VBox/Main/src-client/ConsoleImplConfigCommon.cpp)
recognizes the `VBoxInternal/` extra-data prefix. Confirm the effective
configuration in the log and check recompiler statistics before concluding
which execution path actually ran. If the configuration is rejected or
the VM fails to initialize, record that failure rather than enabling
additional features at random.

Restore the global extra-data key to its original value after testing.
If it was absent before the test, remove it:

```sh
VBoxManage setextradata global VBoxInternal2/EnableX86OnArm
```

## Development order

1. Establish an interpreter-only firmware baseline, then test controlled
   real-mode and protected-mode code with disposable media.
2. Compare threaded and native recompilation for the same workload.
3. Resolve guest CPU feature, segmentation, paging and device issues
   before testing 32-bit operating systems, then 64-bit guests.
4. Add multiprocessor, timing and saved-state coverage after single-vCPU
   execution works.

Do not advertise support or enable the compile-time GUI gate until these
checks succeed on actual Arm64 hosts. Keep Unicorn pinned for standalone
reference tests; reconsider it only if a measured gap justifies another
backend and the licensing boundary can be resolved.

These commands and options were checked against the fork source, not
executed on an Arm64 host. No guest boot or performance result is asserted.
