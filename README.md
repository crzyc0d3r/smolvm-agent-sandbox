# smolvm-agent-sandbox

Agent sandboxing has a trilemma. Teams running LLM agents at scale need all
three of these at once, and until recently no single open-source runtime
delivered them together:

1. **Kernel isolation** — a coding agent executes code it just wrote. In a
   container that code shares the host kernel with every other process; one
   kernel exploit reaches everything on the machine.
2. **GPU access inside the sandbox** — most VM runtimes can't expose a GPU
   at all, and the container runtimes that can are back to sharing the
   kernel. Gaining the GPU usually means giving the isolation back.
3. **Live environment forking** — trying five different next steps from the
   same point in an agent's run means either replaying the whole run five
   times, or forking the live environment and discarding the copies.

Training Kimi K3 reportedly took 51 million sandboxes, and its team built a
custom Firecracker-based microVM stack (AgentENV) to get all three
properties. [smolvm](https://github.com/smol-machines/smolvm) (Apache-2.0)
is the open-source runtime that packs the same three properties into one
binary: per-workload microVMs with their own kernel booting in under 200ms,
OCI images straight from Docker Hub, `--gpu`/`--cuda` passthrough modes,
default-deny networking with host allow-lists, portable `.smolmachine`
artifacts, and state forking.

This repo gives you both halves of that story:

* **`walkthrough.sh`** — the real CLI session (install → ephemeral VM →
  persistent machine → GPU run → network allow-list → pack → restore),
  runnable on any macOS/Linux box with smolvm installed.
* **`smolvm_sim/`** — a dependency-free Python simulator of the runtime's
  semantics, so every behavior above (plus forking and elastic memory) can
  be executed, inspected, and asserted anywhere — including machines with
  no virtualization support at all. `selfcheck.py` pins the semantics down
  as a test suite.

## Architecture

```mermaid
flowchart LR
    subgraph host["host machine"]
        DRV["GPU drivers\n(Vulkan stack / NVIDIA)"]
        STORE["named-machine store\n(state/*.json)"]
    end

    CLI["cli.py\n(machine run/create/start/exec/fork, pack create)"]
    CLI --> MGR["manager.py\npersistence"] --> STORE
    CLI --> VM

    subgraph VM["MicroVM (machine.py) — own kernel per VM"]
        FS["private filesystem"]
        NET["network.py\ndefault deny + allow-list"]
        GPU["gpu.py\n--gpu | --cuda modes"]
    end
    GPU -. host does the compute .-> DRV

    VM -- "fork()" --> VM2["independent copy\n(new kernel, same state)"]
    VM -- "pack.py" --> ART["stub + .smolmachine\nportable artifact"]
    ART -- "create --from" --> VM3["identical machine\nanywhere"]
```

## Code map

| Path | Responsibility |
| --- | --- |
| `smolvm_sim/machine.py` | The microVM: private kernel id, sub-200ms deterministic boot, command execution against the image, elastic 4 vCPU / 8 GiB resource model, `fork()` returning an independent exact copy. |
| `smolvm_sim/images.py` | Minimal OCI-style catalog (`alpine`, `python:3.12-alpine`): which binaries exist inside each image. |
| `smolvm_sim/network.py` | Guest networking policy: off by default, `--net` to enable, `--allow-host` list enforced on every request. |
| `smolvm_sim/gpu.py` | The two GPU modes — `--gpu` (general graphics device, host driver computes; Linux needs virglrenderer + Mesa Vulkan, macOS works out of the box) vs `--cuda` (routed through the host NVIDIA driver, nothing installed in-guest). |
| `smolvm_sim/pack.py` | `pack` → stub + `.smolmachine` (tar with a full state manifest); `restore` rebuilds the identical machine from it. |
| `smolvm_sim/manager.py` | JSON persistence for named machines so CLI calls survive across processes; ephemeral runs never touch it. |
| `smolvm_sim/cli.py` | `argparse` front-end mirroring the real commands (`machine run/create/start/exec/stop/fork/list`, `pack create`, `--net --gpu --cuda --allow-host --image --name --from`). |
| `demo.py` | Scripted offline tour: all eight behaviors end to end, with a runtime-comparison table for the trilemma. |
| `selfcheck.py` | Verification suite (isolation, ephemeral cleanup, network policy, GPU gating, pack/restore round-trip, fork independence, elastic memory, CLI subprocess round-trip). |
| `walkthrough.sh` | The real smolvm CLI session, guarded step by step. |
| `run_all.sh` | Runs the numbered CLI examples in order and summarizes results; installation is a separate step. |
| `scripts/_lib.sh` | Shared output helpers and a guard that checks whether smolvm is installed. |
| `scripts/00_install.sh` | Installs the real smolvm CLI. |
| `scripts/01_smoke_test.sh` | Starts an ephemeral Alpine machine and checks guest execution. |
| `scripts/02_create_agentvm.sh` | Creates and starts a persistent Python agent machine. |
| `scripts/03_gpu_check.sh` | Checks optional GPU modes and reports unsupported hosts. |
| `scripts/04_network_policy.sh` | Demonstrates disabled networking and host allow-list behavior. |
| `scripts/05_pack.sh` | Builds a portable machine artifact. |
| `scripts/06_restore_from_pack.sh` | Restores a named machine from the packed artifact. |
| `scripts/07_create_from_smolfile.sh` | Creates and starts a machine using the declarative configuration. |
| `Smolfile` | Python image, CPU/memory settings, and network allow-list for the declarative example. |

How the pieces fit: `cli.py` builds a `MicroVM` from flags (persisting named
ones through `manager.py`); `machine.py` consults `images.py` for what can
run, `network.py` before anything touches a host, and `gpu.py` at boot;
`pack.py` serializes a machine's `state()` into the portable artifact that
`machine create --from` rebuilds.

## Run it

Requires Python 3.10+. No third-party packages.

```bash
python selfcheck.py      # verification suite (exit 0 = all pass)
python demo.py           # narrated end-to-end tour of the semantics

# the same commands the real CLI takes:
python -m smolvm_sim.cli machine run --net --image alpine -- sh -c "echo 'Hello from a microVM' && uname -a"
python -m smolvm_sim.cli machine create --net --image python:3.12-alpine --name agentvm
python -m smolvm_sim.cli machine start --name agentvm
python -m smolvm_sim.cli machine exec --name agentvm -- python3 --version
python -m smolvm_sim.cli pack create --image python:3.12-alpine -o ./agentvm
python -m smolvm_sim.cli machine create --name agentvm-copy --from agentvm.smolmachine
```

### The real thing

On a macOS or Linux machine with virtualization support:

```bash
curl -sSL https://smolmachines.com/install.sh | bash
bash walkthrough.sh
```

To run the individual examples instead, install the CLI once and use the
ordered runner from the repository root:

```bash
bash scripts/00_install.sh
bash run_all.sh
```

The numbered scripts can also be run separately, for example
`bash scripts/01_smoke_test.sh`. The runner creates named machines and pack
artifacts; it does not run the installer for you.

The real runtime exposes forking through its runtime/SDK rather than the
CLI; the simulator surfaces it as `machine fork` so the property is easy to
play with.

## When containers are still the right call

Containers build faster and have a larger ecosystem, and for stateless
services that never execute untrusted code the shared kernel is not a
meaningful risk. A microVM runtime earns its place when the workload
executes untrusted code, needs a GPU inside the sandbox, or needs to branch
a live environment mid-run — the exact combination agent systems keep
hitting.

## Upstream

* smolvm: https://github.com/smol-machines/smolvm (Apache-2.0)
* Installer: https://smolmachines.com/install.sh
