# GPU sizing and cloud options for Cincog

Verified **13 November 2026** against official documentation. USD prices exclude tax and unspecified ancillary costs. Sizing is a planning estimate, not a benchmark. No account eligibility, live capacity, deployment, inference or purchase was tested.

## Recommendation

Start with **one RunPod Secure Cloud A40, 48GB VRAM**, and persistent network storage. It is the cheapest straightforward home among these options for the existing Python framework, Ollama and browser tracker. Its listed **$0.59/hour** includes 9 vCPU and 50GB RAM. Fifty billed GPU hours plus 100GB of network storage costs **$36.50/month**, before temporary container storage. [RunPod prices](https://www.runpod.io/pricing)

A 24GB GPU is enough for three 16k contexts sharing an 8B quantized model; 48GB leaves room for larger or distinct models. Use **Modal** later for Python-driven batch workers and C3 execution environments. **DigitalOcean** offers conventional VM convenience at a premium. **Hugging Face** is strongest for a shareable app or managed model endpoint.

At approximately **$40/month**, use sessions or scale-to-zero. The A40 alone costs about **$430.70 for 730 continuously allocated hours**. Multiple GPUs are justified by model memory or measured throughput, not by agent messaging itself.

## Sizing: shared agents versus distinct models

Here, 16k means **16,384 total tokens per active sequence**, covering input and output together. It is not 16k for every message or history component.

- **Three agents sharing a model:** one weight copy, independent histories and three active attention caches. Different personas/prompts do not require separate weights.
- **Three distinct resident models:** three weight sets plus one cache each. Three parallel requests to each model would mean nine contexts instead.

Saved conversation history is CPU/storage data; the active GPU KV cache is separate. Cache reservation versus actual allocation depends on the inference engine. Sharing weights does not share private observations.

### Memory calculation

For a full-attention grouped-query transformer:

```text
KV bytes = sequences × tokens × layers × KV heads × head dimension
           × 2 (keys and values) × bytes per element
VRAM = resident weights + KV caches + runtime headroom
```

FP16/BF16 cache elements use two bytes. Weight and cache quantization are independent. Temporary activations, CUDA graphs, quantization metadata and fragmentation require additional memory.

Local inspection found the installed Qwen3-8B Q4_K_M file is **5,225,374,496 bytes = 4.87GiB**, with **36 layers, 8 KV heads, head dimension 128**, and native context metadata 40,960. Official Qwen3-14B/32B configurations use 40/64 layers, also 8 KV heads and head dimension 128; model cards report 14.8B/32.8B parameters. [14B configuration](https://huggingface.co/Qwen/Qwen3-14B/blob/main/config.json), [14B card](https://huggingface.co/Qwen/Qwen3-14B), [32B configuration](https://huggingface.co/Qwen/Qwen3-32B/blob/main/config.json), [32B card](https://huggingface.co/Qwen/Qwen3-32B)

| Architecture | FP16/BF16 KV per 16k sequence | Three contexts |
|---|---:|---:|
| Qwen3-8B | 2.25GiB | 6.75GiB |
| Qwen3-14B | 2.50GiB | 7.50GiB |
| Qwen3-32B | 4.00GiB | 12.00GiB |

The measured 8B Q4 file plus three contexts totals **11.62GiB before overhead** when shared, or **21.35GiB** for three independent weight copies. Other architectures and quantization formats differ.

### Practical GPU targets

Assumptions: three concurrent 16k sequences, Qwen3-like architecture, full GPU residency and FP16/BF16 caches. Q4/Q8 describe weights. Larger-model weights are estimates, not locally measured files. Capacities below are provider-marketed GB; calculations above use GiB. Verify usable memory and the actual engine.

| Weights | Shared model, three contexts | Three distinct models, one context each |
|---|---|---|
| 8B Q4 | **24GB** | **48GB** |
| 8B Q8 | **24GB** | **48GB** |
| 8B BF16 | **32–48GB** | **64–80GB** |
| 14B Q4 | **24GB** | **48GB** |
| 14B Q8 | **32–48GB** | **64–80GB** |
| 14B BF16 | **48GB** | **120–144GB aggregate**; 96GB tight |
| 32B Q4 | **48GB** | **96GB preferred**; 80GB marginal, validate full contexts |
| 32B Q8 | **64–80GB**; 48GB tight | **128–144GB aggregate** |
| 32B BF16 | **80–96GB**; validate 80GB | **240–256GB aggregate** |

These are planning targets, not universal minimums. Aggregate VRAM only helps with deliberate model placement or supported model splitting. Three independent models can use separate GPUs; their messages do not need NVLink. Splitting one model across GPUs is different: tensor transfers make interconnect bandwidth important, and VRAM does not automatically pool.

Ollama prefers one GPU when a model fits, otherwise spreads it across GPUs. Its `q8_0` KV cache uses approximately half the default `f16` memory; `q4_0` approximately a quarter, with task-dependent quality effects. Cache quantization requires Flash Attention and is a global server option. [Ollama FAQ](https://docs.ollama.com/faq)

A sensible first capability test is **8B versus 14B on one 48GB GPU**. A 32B model fitting in memory does not guarantee better grounded reports or decisions. Record weights, quantization, context and sampling settings; measure valid decisions, retries, cycle time, tokens and peak VRAM. See [model controls](model-controls.md).

## Current implementation and configuration

C2 makes **seven decisions per play**: `advise` 2, `commit` 2, `choose` 1, `resolve` 0, and `report` 2. The two commitment decisions are actions; only OC also sends a message during `commit`. Calls within a run are synchronous. The default plan has two workers, **one shared model-request slot**, and context **4096**; buying more GPUs alone will not create concurrency. [Authoring](../src/cincog/authoring.py), [batch execution](../src/cincog/batch.py), [runtime](../src/cincog/runtime.py)

For three concurrent requests across independent runs, copy the raw [rolling plan](../examples/c2/rolling-plan.json), retain its required fields, and change:

```python
plan["replicas"] = 3
plan["max_workers"] = 3
plan["agents"]["num_ctx"] = 16384
plan["agents"]["max_concurrent_requests"] = 3
```

Configure the Ollama server with `OLLAMA_NUM_PARALLEL=3`; verify allocation and overlap. This does not parallelize one phase or change information ordering. The plan currently permits at most four shared model requests. For three distinct models with one request each, use `OLLAMA_NUM_PARALLEL=1` and an appropriate `OLLAMA_MAX_LOADED_MODELS`, such as 3, avoiding nine reserved contexts. [Ollama concurrency](https://docs.ollama.com/faq)

The plan binds **one client/model across all roles**. Role-specific clients are possible through Python `BatchExperiment.policy_factory`, but are not plan-schema fields yet. Requests use `keep_alive="10m"`; retaining weights is not cloud shutdown or billing control. [Bindings](model-controls.md), [client implementation](../src/cincog/ollama.py)

The adapter accepts **localhost HTTP Ollama only**. Run Cincog beside Ollama on the remote machine, or use an SSH local forward. Managed HTTPS/OpenAI-compatible endpoints require an adapter for authentication, structured outputs, retries, cold starts, identity and usage logging.

The tracker also binds to loopback with strict host checks. SSH tunneling fits; public HF/Modal hosting needs binding/authentication changes. Preserve records independently of ephemeral compute. Future C3 code workers should be isolated from the controller and ledger, and need not each have a GPU.

## Provider prices and fit

Public list prices are not confirmed stock or account quotas. RunPod's **Secure Cloud** selector was verified.

| Product | Useful hourly GPU prices | Host resources / extras |
|---|---|---|
| RunPod Secure Pods | A5000 24GB **$0.27**; A40 48GB **$0.59**; A6000 48GB **$0.69**; L40S 48GB **$1.09**; A100 PCIe 80GB **$2.09**; RTX Pro 6000 96GB **$2.69** | CPU/RAM included; storage extra |
| RunPod Serverless | 24GB L4/A5000/3090 class **$0.75**; 48GB A40/A6000 **$1.22**; 48GB L40/L40S/6000 Ada **$1.89**; A100 80GB **$2.99** | Worker compute; storage extra; hardware classes contain alternatives |
| Modal Functions | L4 24GB **$0.7992**; A10 24GB **$1.1016**; L40S 48GB **$1.9512**; A100 80GB **$2.4984** | GPU only; CPU **$0.04716/physical-core-hour**, RAM **$0.007992/GiB-hour** extra |
| HF Spaces | L4 24GB **$0.80**; L40S 48GB **$1.80**; A100 80GB **$2.50**; RTX Pro 6000 96GB **$2.75** | L40S includes 8 vCPU/62GB RAM/380GB ephemeral disk; plan/storage extra |
| HF Endpoints | GCP L4 24GB **$0.70**; AWS L4 **$0.80**; AWS L40S 48GB **$1.80**; AWS A100 80GB **$2.50** | Managed instance; GPU table does not separately itemize CPU/RAM |
| DO GPU Droplets | RTX 4000 Ada 20GB **$0.76**; L40S/RTX 6000 Ada 48GB **$1.57**; H100 80GB **$4.41**; H200 141GB **$4.47**; MI300X 192GB **$2.59** | L40S: 8 vCPU/64GiB RAM/500GiB NVMe, 10,000GiB transfer allowance |

Sources: [RunPod](https://www.runpod.io/pricing), [Modal](https://modal.com/pricing), [Spaces](https://huggingface.co/docs/hub/spaces-gpus), [Endpoints](https://huggingface.co/docs/inference-endpoints/pricing), [DO](https://www.digitalocean.com/pricing/gpu-droplets).

RTX 6000 Ada 48GB and RTX Pro 6000 Blackwell 96GB are different GPUs. AMD's attractive memory price entails ROCm/dependency validation; do not assume identical setup ease or throughput.

### RunPod: inexpensive remote workspace

Pods offer SSH, Jupyter, editor integration, templates and web proxies. There is no monthly membership gate; on-demand deployment requires credit for at least one hour. Compute and Pod disks bill per second, with free ingress/egress. Pods are managed containers: nested Docker/Compose, Windows and UDP are unsupported. That matters for future C3 sandbox packaging. [Overview](https://docs.runpod.io/pods/overview), [billing](https://docs.runpod.io/pods/pricing)

| Storage | Running | Stopped | Retention |
|---|---:|---:|---|
| Container disk | $0.10/GB-month | Free | Erased on stop |
| Volume disk | $0.10/GB-month | $0.20/GB-month | Survives stop, lost on termination |
| Standard network volume below 1TB | $0.07/GB-month | Same | Survives Pod termination |

Stopping releases GPUs; restarting can encounter unavailable capacity. Network storage supports redeployment, but back up research records separately. [Lifecycle](https://docs.runpod.io/pods/manage-pods)

Serverless Flex workers scale to zero. Billing includes loading, execution and the idle timeout, default five seconds; scaled-down workers are free apart from storage. Active workers stay running; discounts require sales inquiry. Repeated cold starts between experimental phases can undermine savings. [Serverless billing](https://docs.runpod.io/serverless/pricing)

### Modal: Python-driven batches and workers

Starter is **$0 base + compute**, with **$30 monthly compute credit**, 10 concurrent GPUs/100 containers, 1TiB-month volume storage and 1TiB monthly egress included. GPU use requires a payment method. Region selection has a listed 1.15–1.75x multiplier. [Pricing](https://modal.com/pricing)

Loading and warm idle time are billed; default post-request retention is 60 seconds. Scaling to zero ends compute charges. Starter platform logs last **one day**, so retain Cincog's ledger separately. This is a Python deployment platform rather than a persistent SSH workspace. C3 Sandboxes are useful isolation, but have **3x Function CPU/RAM rates**; GPU rates stay standard. Package inference and CPU code workers separately. [GPU setup](https://modal.com/docs/guide/gpu), [Sandbox pricing](https://modal.com/pricing)

### Hugging Face: app versus endpoint

**Spaces** suit shareable browser apps. Conventional new Gradio/Docker compute Spaces require a paid plan: personal PRO is **$9/month**, with hardware extra. CPU Basic has zero hourly hardware cost. PRO includes Dev Mode SSH/VS Code. [Plans](https://huggingface.co/pricing), [hardware rules](https://huggingface.co/docs/hub/spaces-gpus)

Starting/Running Spaces bill by the minute, even unused; builds are free. Paid hardware never sleeps by default. Configure sleep or pause to stop GPU billing. Included disk is ephemeral; current documentation recommends attached **Storage Buckets** for persistent files, with separate storage allowances/pricing. [Space storage](https://huggingface.co/docs/hub/spaces-storage)

**Endpoints** are managed model APIs without underlying-machine SSH access. They bill initializing/running instances by the minute. Scale-to-zero defaults to one hour inactivity; restarting can take minutes and return 503 unless the client uses the documented wait header. [FAQ](https://huggingface.co/docs/inference-endpoints/faq), [autoscaling](https://huggingface.co/docs/inference-endpoints/guides/autoscaling)

Endpoint pricing requires an **active subscription and credit card**, but does not explicitly identify PRO as a mandatory $9 fee. Do not assume that surcharge: confirm account billing activation and quota. The conventional Spaces paid-plan gate is explicit. [Endpoint billing](https://huggingface.co/docs/inference-endpoints/pricing)

**ZeroGPU** is a distinct exception: eligible free accounts can host two Spaces, but it is Gradio-only with function durations, quotas and queues. PRO includes 40 minutes/day; extensions cost $1 per 10 minutes. It is suitable for small demos, not a persistent Ollama backend. [ZeroGPU](https://huggingface.co/docs/hub/spaces-zerogpu)

### DigitalOcean: VM convenience, higher cost

GPU **Droplets**, not Pods, provide Linux VMs, SSH, AI-ready images and optional 1-click models. No Paperspace-style membership fee is listed. They fit integrated VM/database/storage deployment, but **powering off does not stop charges**: destroy the Droplet to release billing. Per-second charges have a minimum of 60 seconds or $0.01, whichever is higher. Retained snapshots/storage cost extra. [Overview](https://docs.digitalocean.com/products/gpu-droplets/), [billing](https://docs.digitalocean.com/products/droplets/details/pricing/)

The current catalog places L40S/RTX Ada options in Toronto. Account quota and actual stock remain unverified. Spot and reserved contracts have separate conditions and are not the on-demand prices above. [Availability](https://docs.digitalocean.com/products/droplets/details/gpu-availability/)

## Multi-GPU options

| Provider | Configuration and combined GPU price |
|---|---|
| RunPod | Select GPU count on a suitable host, or independent Pods. **2xA40 $1.18/h; 3xA40 $1.77/h**, before storage, if available at list rate; arithmetic, not verified offers. |
| Modal | `gpu="L40S:2"`: **$3.9024/h** plus CPU/RAM. Up to eight L4/L40S/A100 and several high-end GPUs per container on one machine; A10 up to four. More than two usually increases allocation waits. |
| HF | Fixed shapes: **4xL4 $3.80/h; 4xL40S $8.30/h; 8xL40S $23.50/h**. Three separate L40S endpoints total **$5.40/h**. |
| DO | Single or high-end eight-GPU VMs. Three independent L40S Droplets: **$4.71/h**; eight H100s: **$35.28/h**. No listed two/three-L40S VM shape. |

Sources: [RunPod configuration](https://docs.runpod.io/pods/manage-pods), [Modal GPU counts](https://modal.com/docs/guide/gpu), [HF pricing](https://huggingface.co/pricing), [DO configurations](https://docs.digitalocean.com/products/gpu-droplets/), [DO rates](https://docs.digitalocean.com/products/droplets/details/pricing/).

Keep one controller responsible for phase ordering and each run's record. Independent model servers need ordinary authenticated network connections. Separate vLLM processes sharing a GPU need explicit memory budgets; defaults intended to occupy most GPU memory will conflict.

## $40/month examples

These use **billed time**, including startup/idle periods where applicable. Credits are assumed unused by other work. An always-on CPU controller, taxes and unlisted storage are additional.

| Configuration | Monthly estimate |
|---|---:|
| RunPod A40, 50 hours + 100GB network storage | **$36.50**, plus container disk |
| RunPod 2xA40, 25 elapsed hours + same storage | **$36.50**, plus container disk |
| RunPod 3xA40, 18 elapsed hours + same storage | **$38.86**, plus container disk |
| Modal L40S, 30 hours, two billed CPU cores + 16GiB RAM | **$65.20 compute; $35.20 after $30 credit** |
| HF L40S Space, 15 hours + PRO | **$36.00**, plus persistent storage |
| HF GCP L4 Endpoint, 50 instance-hours | **$35.00 compute**; other account charges unassumed |
| DO L40S, 25 provisioned hours | **$39.25**, plus retained snapshots/storage |

Modal arithmetic: `$1.9512 + 2×$0.04716 + 16×$0.007992 = $2.173392/hour`. Compare complete instance costs, and measure cost per completed experiment rather than hourly GPU price alone.

## Next implementation steps

1. Validate one 48GB Pod with local Ollama, durable storage and a tunneled tracker.
2. Test bounded three-request concurrency, then compare 8B/14B under identical experimental settings.
3. Add authenticated hosted-provider and per-role model bindings before adopting managed endpoints.
4. Separate durable control/records from temporary GPU workers and isolated C3 code workers; revisit Modal for this layer.

These are future recommendations. Cloud deployment, hosted-provider adapters, within-phase parallel calls and a C3 execution environment were not implemented by this research.
