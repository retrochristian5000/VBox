# kBuild host bootstrap

## One-command build

On macOS and Linux, run `./build.sh` from the source checkout. The wrapper
configures the tree, loads `env.sh`, and runs the exact host `kmk` binary
from `KBUILD_BIN_PATH`. It uses root-level `env.sh` and `AutoConfig.kmk`;
custom locations for these two files require manual configuration.

Use `./build.sh --build-debug -- -j4` for a debug build with four jobs, or
`./build.sh --reuse-config -- -j4` to skip configuration after a successful
setup. Reuse is explicit: reconfigure after changing toolchains, SDKs or
configuration options. The wrapper stops on configuration failures and
preserves the build command's exit status. It does not install packages,
clean outputs, modify LocalConfig.kmk, or update remote dependency pins.

The shell wrapper smoke tests can be run with `./tools/test-build.sh`.
They use temporary mock executables, not a full VirtualBox build.

## Bundled kBuild

The Git submodule stores the kBuild project at `kBuild/`, with its
runtime data and platform binaries under `kBuild/kBuild/`.
The configure script recognizes both the repository root and the runtime
data directory. It probes `kmk --version` and `kmk_ash -c 'exit 0'` from
the actual host platform directory; a target architecture is not the
architecture of the build tools.

On native macOS and Linux hosts, normal `./configure` (or
`python3 configure.py`) initializes the bundled submodule if absent and
builds it from its existing `bootstrap.gmk` if the bundled tools do not
run. It uses the pinned submodule, not a remote branch tip. Working
prebuilt tools are reused. An explicit `--with-kbuild-path` or
`KBUILD_PATH` selects an existing installation and is never rebuilt
automatically.

The upstream bootstrap requires GNU make, a native C/C++ toolchain and
Autotools (including autoreconf, automake and their required helper tools).
On macOS, install the Xcode command-line tools and make the Autotools
available on PATH. Configure resolves the active macOS SDK with xcrun
rather than assuming an old SDK directory exists. The bootstrap uses
release host tools, runs stage1 before stage2, and does not inherit the
VBox cross-target settings.

## Apple developer tools

Configure accepts the full Xcode app, its `Contents/Developer` directory,
or standalone Command Line Tools. It prefers `--with-xcode-path` or
`DEVELOPER_DIR`, then the active `xcode-select -p` directory, followed by
standard installation locations. The selected directory is passed to
`xcrun` for discovery of Clang, Clang++, ld, ar, ranlib and the macOS SDK.
It is carried into the kBuild bootstrap and generated `env.sh`.
Standalone Command Line Tools do not require `xcodebuild`; full Xcode
version discovery is separate from tool discovery. A version-query warning
may indicate unfinished first-launch setup or an unaccepted license.
No system-wide developer selection or license acceptance is performed.

For a specific installation:

```sh
./configure --with-xcode-path=/Applications/Xcode.app
# or select standalone CLT for this invocation only:
DEVELOPER_DIR=/Library/Developer/CommandLineTools ./configure
```

Use `--with-macos-sdk-path` or `--with-macossdk-path` to explicitly
select an SDK directory. An explicit `--with-clang-path` selects an
alternate compiler directory for configure's C/C++ checks.

References: [Apple developer tool selection](https://developer.apple.com/documentation/xcode/configuring-command-line-tools-settings)
and [Installing Command Line Tools](https://developer.apple.com/documentation/xcode/installing-the-command-line-tools/).

The upstream bootstrap writes generated config headers, build stamps and
host binaries inside the kBuild submodule. These are local build products;
inspect submodule status before committing and do not commit generated
binaries or force-reset local changes. Existing bootstrap stamps may need
manual review if a previous interrupted installation left missing tools.
No system-wide installation is performed.

Windows and other hosts retain detection-only behavior. If bootstrap
fails, configure reports the failure and does not proceed with missing
tools. The source-bootstrap path is not a substitute for the other VBox
build dependencies.

Reference: [pinned kBuild bootstrap.gmk](https://github.com/VirtualBox/kbuild/blob/796fb76dfbe4f806d37d30ac0ac1a05ef9f425ff/bootstrap.gmk).
