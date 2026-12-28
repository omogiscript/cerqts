<p align="center">
  <img src="editors/vscode/icons/omogiscript-logo-animated-loop.svg" alt="OmogiScript logo" width="160">
</p>

# OmogiScript

**OmogiScript is a systems language that runs like a script.** A web browser, a web server, an operating system, game console emulators and a circuit simulator are all written in it.

One language and one toolchain, from a script to bare metal.

![A web browser written in OmogiScript rendering godotengine.org, with its inspector open](docs/media/omsbrowser.gif)

![cerqts, a circuit simulator written in OmogiScript, running a game console CPU](docs/media/cerqts_console.gif)

More cerqts demos: [remote car](docs/media/cerqts_remote_car.gif) · [train](docs/media/cerqts_train.gif) · [plane](docs/media/cerqts_plane.gif) · [Arduino blink](docs/media/cerqts_blink.gif)

![The emulator suite running Tobu Tobu Girl](docs/media/emu_tobu.gif)

<!-- GIF: the emulator suite on an Android phone -> docs/media/android.gif -->

## Built with OmogiScript

OmogiScript is proven by what is written in it.

| Project | What it is | Where |
|---|---|---|
| **Web browser** | Own HTML parser, CSS engine, network loader and JavaScript engine, drawn through the standard UI library. Renders real pages such as the godotengine.org homepage. | [omsbrowser](https://github.com/omogiscript/omsbrowser) |
| **Operating system** | A UEFI OS with a window manager and apps (terminal, text editor, file explorer, system monitor, settings, about). Boots in QEMU. | `examples/systems/mini_os/` |
| **omsgrep** | A grep clone. Ships next to the engine on Windows and is used to search the standard library and source. | `examples/programs/omsgrep/` |
| **Web server and site** | A pharmacy stock and sales site with user roles, served by the standard `HttpServer` module and stored in SQLite. | `examples/programs/pharmacy/` |
| **Emulators** | Game Boy, Game Boy Color, Game Boy Advance, PS1 and N64 cores behind one front end. The whole suite runs on Android. | [omsemu](https://github.com/omogiscript/omsemu) |
| **[cerqts](https://github.com/omogiscript/cerqts)** | A circuit simulator for building your own Arduinos, CPUs and computers: draw a circuit, write a sketch and run both together. Includes an ATmega328P (AVR) core, analog parts, logic parts, a sketch editor and serial monitor, and chips you design yourself that nest at any depth. Also runs on Android. Examples include an 8-bit computer built from logic parts and a small game console. | separate repository |
| **[textkit-oms](https://github.com/omogiscript/textkit-oms)** | Text editing for OmogiScript apps: a drop-in editor widget plus headless `Editor`, `Doc`, `Term` and `Highlighter` pieces. Installed as a package (`oms pkg add textkit_oms github:omogiscript/textkit-oms`); used by cerqts and omscode. | separate repository |
| **[omscode](https://github.com/omogiscript/omscode)** | A code editor built on textkit-oms: custom title bar, selection, clipboard, undo/redo, find and a built-in terminal. | separate repository |
| **[yaphe-engine](https://github.com/omogiscript/yaphe-engine)** | A 2D and 3D rigid-body physics engine with wheels, differential-drive robots and distance sensors. Built first for cerqts. v0.0.1 draft, used by cerqts. | separate repository |

## Try it

```
module Console = import "standard/1/Console.oms";

function main() => int {
    Console.println("Hello, OmogiScript");
    return 0;
}
```

`Console.println`, `print` and `log` take several values, structs and fixed-size arrays, much like `console.log`:

```
struct Point { x: int = 1; y: int = 2; }

let p: Point;
let a: [3]int;
Console.println("point", p, true);   // point Point { x: 1, y: 2 } true
Console.println(a);                  // [0, 0, 0]
```

```
oms hello.oms
```

## Install

**Linux** (x86_64, Ubuntu 24.04 or newer):

```bash
curl -fsSL https://raw.githubusercontent.com/omogiscript/omogiscript/main/tools/installer/install.sh | sh
```

**Windows** (x64, PowerShell):

```powershell
irm https://raw.githubusercontent.com/omogiscript/omogiscript/main/tools/installer/install.ps1 | iex
```

From Command Prompt (cmd):

```bat
powershell -NoProfile -ExecutionPolicy Bypass -c "irm https://raw.githubusercontent.com/omogiscript/omogiscript/main/tools/installer/install.ps1 | iex"
```

Then open a new terminal and run `oms --version`.

To update, run `oms update`. To remove everything, run `oms uninstall --purge`.

See the [installation guide](docs/guide/INSTALL.md) for manual installs and Android, or the [build guide](docs/guide/BUILD.md) to build from source.

## Quick tour

```
oms file.oms                      # run (JIT)
oms --watch file.oms              # restart on change; use for servers
oms --make -o out.exe file.oms    # native build (-O 0..3)
oms --target linux --make -o out file.oms
oms --target uefi --make file.oms                    # build a UEFI app (see below)
```

**UEFI apps** need `lld-link`, LLVM's linker for PE binaries, even on Linux. Add `--run` to boot the app in QEMU, which also needs UEFI firmware and a display. On Ubuntu 24.04:

```bash
sudo apt-get install -y lld qemu-system-x86 ovmf
oms --target uefi --make --entry efi_main --run examples/systems/serial_hello.oms
```

With `--run`, leave out `-o`, or point it inside an `EFI/BOOT/` folder. If `lld-link` is not on your PATH, pass `--toolchain <folder containing lld-link>`.

Use a C library by importing its header:

```
extern "lib.h", "lib.dll" { }
```

Use a package, or publish your own:

```
oms pkg init app
oms i github:alice/json
```

```
module Json = import "json";
```

## Why OmogiScript

- **Script-like:** `oms file.oms` runs through the JIT. No build system needed. `--watch` restarts on change.
- **Native:** `oms --make -o out.exe file.oms` builds ahead of time through LLVM (`-O 0..3`). Targets: windows, linux, macos, android, ios, wasm, uefi.
- **C and C++ interop:** import a header and call the library directly, including templates and overloaded functions. No binding code to write. (C++ exceptions and non-trivial classes are untested.)
- **App UIs with CSS:** the standard UI library has its own CSS subset engine with flexbox, a limited grid and `@media` queries that re-apply on resize.
- **Android from one command:** builds a signed APK, installs it and launches it. The emulator suite and the cerqts circuit simulator run on Android.
- **Bare metal:** freestanding UEFI apps, inline `asm`, `interrupt`/`naked` functions, `packed`, `align`, `volatile`.
- **Packages:** push, install and update libraries, with GitHub tags as the registry. In real use: cerqts builds on yaphe-engine and textkit-oms, and omscode on textkit-oms.
- **One language for everything:** tools, tests, build steps and helper scripts are plain `.oms` files. No Python, PowerShell or Makefile layer.

## Learn it once, add what you need

A new kind of project should not mean starting over with a new language. The syntax and the `oms` command stay the same, and you learn the part your project needs.

| You want to... | Start with |
|---|---|
| Write a quick script | `oms file.oms`, `Console`, `fs` |
| Build a web server | `HttpServer`, `Json`, `--watch` |
| Make a GUI or game | `Ui`, `Canvas` |
| Ship a native program | `--make`, `defer`, `arena` |
| Go to bare metal | `--target uefi`, `asm`, `volatile` |

Each area still has its own concepts to learn, and platform support varies (see [Status and known issues](#status-and-known-issues)). One language does not mean one giant program: you can write small tools that each do one job, like `omsgrep`.

The syntax is close to C++ and JavaScript, with C-like semantics: explicit types, pointers, manual memory with `defer`, `arena` and destructors, plus classes, interfaces, closures, generics, ranges and `match`.

## Why not the language you already use?

Maybe just use it idek 🤷‍♀️ I like to code a lot of different stuff, so I made a language where I can draft things and eventually have the same code build into a fully releasable app, without having to think about how I'll get it to Android, web and desktop later. Also, low level stuff. I like low level stuff.

## Performance

**Fast:** on 14 small benchmarks on one Windows laptop (i7-1165G7, December 2026, commit `40bf99353`, best of 5), ahead-of-time builds ran about level with C: a geomean of 1.05x the time of clang and 0.99x the time of gcc (lower is faster). In the same run, against clang's C, Zig was 1.06x, Rust 1.12x and Go 1.45x. The gcc comparison depends heavily on `editdist`, where the gcc build is unusually slow; without it OmogiScript is about 1.06x gcc. These are mostly loops and arrays, so they do not show how a large application performs.

Against clang, the slowest AOT cases were `mandelbrot` (1.31x), `nbody` (1.19x), `editdist` (1.18x) and `spectral` (1.14x). On the library and language tests, compared with C++, the largest gaps were building strings (4.3x), map operations (1.9x), printing (1.5x), calls through function pointers (1.4x) and a contended mutex (1.4x). Most of the others were level or faster.

Setup, full tables and caveats are in [`benchmarks/BENCHMARKS.md`](benchmarks/BENCHMARKS.md). To run everything on your own machine, use `benchmarks\bench.cmd` on Windows or `./benchmarks/bench.sh` on Linux. It checks the answers and saves `benchmarks/out/results.csv` with your CPU, compiler and commit.

## Editor support

A VS Code extension provides a language server, formatter and debugger (hover, completion, go to definition, rename, outline). Install [OmogiScript Language Server](https://marketplace.visualstudio.com/items?itemName=omogiscript.omogiscript-langserver) from the Visual Studio Marketplace, search for "OmogiScript" in the Extensions view, or run `code --install-extension omogiscript.omogiscript-langserver`. The engine is a separate download (see [Install](#install)).

Safety help is there when you want it: the extension shows safety hints by default (you can turn them off) and has a safety check action that runs `--safety-check`, and `safe` regions add stricter compile-time checks to the code you choose. These checks are partial, some mistakes are also caught at run time (see [Status and known issues](#status-and-known-issues)), and none of it guarantees memory safety.

## Documentation

New here? Try [Your first 30 minutes](docs/guide/TUTORIAL.md).

**For details, use the [syntax guide](docs/guide/OMOGISCRIPT_SYNTAX_GUIDE.md).** It is the complete reference for the language, the toolchain, FFI, bare metal, packages and editor tooling, and it is written so an AI assistant can follow it too.

| If you want to... | Read |
|---|---|
| Learn and look up the language | [`OMOGISCRIPT_SYNTAX_GUIDE.md`](docs/guide/OMOGISCRIPT_SYNTAX_GUIDE.md) |
| Use or publish packages | [`PACKAGES.md`](docs/guide/PACKAGES.md) |
| Draw, build GUIs or terminal UIs | [`OmogiScript Canvas guide.md`](docs/guide/OmogiScript%20Canvas%20guide.md) |
| Use interfaces and `can as` | [`OMOGISCRIPT_INTERFACES_AND_CAN_AS_GUIDE.md`](docs/guide/OMOGISCRIPT_INTERFACES_AND_CAN_AS_GUIDE.md) |
| Build the engine from source | [`buildinstructions.md`](docs/compiler/buildinstructions.md) |
| See what is left to fix | [`KNOWN_ISSUES.md`](docs/KNOWN_ISSUES.md) |
| See what changed | [`CHANGELOG.md`](CHANGELOG.md) |

You do not need to memorise the standard library. Ask the engine, or search it with `grep` (Linux) or the bundled `omsgrep` (Windows):

```
oms --doc-show standard/1/Console.oms
oms --doc-search standard/1/std.oms <name>
grep -rn "Vec2" standard/1       # Linux
omsgrep -rn "Vec2" standard/1    # Windows
```

### Using an AI assistant

Give your assistant `OMOGISCRIPT_SYNTAX_GUIDE.md` and tell it to write complete, runnable `.oms` files. It should ask you for `--doc-show` output instead of guessing a module's API. To give it the full picture, also point it at this README (for the project list and what is native versus OmogiScript) and at the `src/mod.oms` of any package you use.

For any screen, also give it the [UI guide](docs/guide/OmogiScript%20UI%20guide.md) and tell it to start from [`docs/guide/ui_guide/app.oms`](docs/guide/ui_guide/app.oms).

## Examples

Runnable examples are in [`examples/`](examples/): programs (such as omsgrep), systems (the UEFI OS), and a 14-benchmark suite in `benchmarks/`. The browser and the emulators have their own repositories: [omsbrowser](https://github.com/omogiscript/omsbrowser) and [omsemu](https://github.com/omogiscript/omsemu).

## What is written in OmogiScript, and what is not

- **The compiler and engine** (`oms`, command `oms`) are C++ on LLVM.
- **The standard library is OmogiScript.** Modules such as `Console`, `String`, `List`, `Map`, `Json`, `Http`, `HttpServer`, `Thread`, `Canvas`, `Ui`, `Gui` and `Fs` are `.oms` source files under `standard/1/`.
- **Native libraries are used, not rewritten.** Where the library needs sqlite, libcurl, Vulkan, OpenGL, GLFW, OpenAL, OpenSSL, ffmpeg or similar, the wrapper is a header import (`extern "lib.h", "lib.dll" { }`) in a small `.oms` file under `standard/1/c/`. There are no hand-written C binding layers.
- **The only C shims** are a few native helpers built per target (stb, miniaudio, glfw), listed in `deps.json`.
- **Packages are plain OmogiScript source** fetched from GitHub tags. cerqts, textkit-oms, omscode and yaphe-engine contain no `extern` declarations at all: they are pure `.oms`, built on the standard library. (A package may bundle native headers and binaries under `native/`; none of these do.)
- **Platform overlays:** per-platform files in `standard/1/platform/<name>/` replace the shared ones at build time (for example the Android window, input, audio and file code), all in OmogiScript.

## Status and known issues

> **Status: 0.0.1 preview.** The syntax is frozen and the compiler is in beta. Runs on Windows, Linux and Android; macOS and iOS are untested. Memory is managed manually and safety checks are partial. See [Status and known issues](#status-and-known-issues).

Honest list, so nothing surprises you:

- **`safe` blocks are partial.** Only some static checks exist. Do not treat `safe` code as memory-safe. Inside `safe` there are runtime checks for divide by zero, fixed array bounds, shift counts, null pointers and signed integer overflow (`--checks=all` applies them everywhere), but no narrowing or raw-pointer bounds checks; `--safety-check` is a compile-time lint that finds some of these mistakes.
- **`try`/`catch` limits:** a thrown value must fit in 256 bytes, a caught derived class is sliced to the base type, and under the JIT, UEFI and wasm it is not thread-safe.
- **Narrowing warns but wraps:** out-of-range literals and implicit narrowing produce a warning and still wrap (they are errors inside `safe`, at the sites it covers).
- **`.value` on an empty `T?` stops the program** with an error; check `!= null` or use `valueOr`.
- **Text templates:** a template used inline uses 64 rotating 512-byte buffers, so print it at once or store it with `let`; a text of 512 bytes or more gets its own heap block and is not cut off (never freed). A stored one is never freed either.
- **Ownership gaps:** `List<T>` destroys its elements on `free()`, `clear()`, `set()`, `pop()`, `removeAt()` and at scope exit. Overwriting a struct that owns a `List` frees the old buffer (100000 overwrites of a 4 KB list stayed at about 5 MB). Copying a list, or a struct that holds one, gives an independent buffer, and copying a struct with a destructor is a compile error unless it has a copy constructor. `Unique`, `Shared` and `Weak` are in `standard/1/Memory.oms`; `Shared` is not thread-safe and using a value after `take()` is not checked.
- **Not built yet:** generics, overloads, classes and interfaces (with inheritance) all work. What is missing is narrower: default methods, inheritance and imports for generic interfaces, interface statics, converting a child interface pointer to its parent, and untyped lambda parameters.
- **Packages:** no solver across packages, no registry beyond GitHub tags, `devDependencies` are read but not resolved.
- **Platforms:** JIT needs host OS = target OS. Programs built so far run on Windows, Linux (x86_64) and Android (arm64, one phone). Standard library modules those programs do not use may still be missing on Linux or Android. macOS and iOS are untested.

Full lists: `docs/KNOWN_ISSUES.md` and section 16 of the syntax guide.

## Contributing

Bug reports and suggestions are welcome: [open an issue](https://github.com/omogiscript/omogiscript/issues/new/choose) (there are templates for bugs, feedback and suggestions). When reporting a compiler bug, please include a minimal repro, the exact command you ran, and the full engine output.

## License

OmogiScript is released under MIT-0 (MIT No Attribution): you may use, modify, copy and redistribute it, with attribution appreciated but not required. See [`LICENSE`](LICENSE).

The repository and its releases also bundle or link third-party components that keep their own licenses. They are listed in [`THIRD_PARTY.md`](THIRD_PARTY.md).