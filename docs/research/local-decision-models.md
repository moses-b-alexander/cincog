# November 23 native decision checkpoint probes

The December 1 Missing Letters panel used 47 checkpoints. Its [roster](../../examples/c4/2026-12-01/panel/roster.json) lists the canonical digests, and its [bindings](../../examples/c4/2026-12-01/panel/bindings.json) identify the names and digests used to serve them.

On 23 November 2026, six additional Windows checkpoints passed the same two live checks in Ollama 0.40.15 on an RTX 4060 with 8 GiB of VRAM. Each received the C4 clue `fire`, first with two options and then with the ordered 64-word bank. Every response supplied an exact menu match, a finite distribution summing to one, and a valid maximum-probability choice. The local Cincog adapter independently replayed all twelve raw replies. Ollama reported the full allocation in VRAM on both calls.

| Additional checkpoint | Download (GB) | GPU allocation for 64 choices (GiB) | Package listing |
|---|---:|---:|---|
| `laya:322m-multilingual-bf16` | 0.66 | 0.68 | [Multilingual Laya](https://ollama.com/library/laya:322m-multilingual-bf16) |
| `laya:421m-english-bf16` | 0.84 | 0.71 | [English Laya](https://ollama.com/library/laya:421m-english-bf16) |
| `laya:421m-typed-decisions-bf16` | 0.84 | 0.74 | [Typed-decisions Laya](https://ollama.com/library/laya:421m-typed-decisions-bf16) |
| `tev1:0.8b-q8_0` | 0.83 | 1.22 | [Tev1 0.8B](https://ollama.com/library/tev1:0.8b-q8_0) |
| `tev1:4b-q4_K_M` | 2.78 | 3.68 | [Tev1 4B](https://ollama.com/library/tev1:4b-q4_K_M) |
| `nimble:9b-q4_K_M` | 5.63 | 5.89 | [Nimble 9B](https://ollama.com/library/nimble:9b-q4_K_M) |

The final column links to the exact packages. Download size uses decimal GB. GPU allocation uses the post-decision Ollama `/api/ps` measurement in binary GiB. The checkpoints were loaded individually. These tests establish that the installed versions accepted those inputs and returned usable distributions. A comparison of policies across many draws is a separate experiment. The [five-model C4 study](https://github.com/moses-b-alexander/cincog/blob/3b668d826b28b70ab67d4bcc6d3c9378ed91209d/docs/research/c4-native-choice.md) uses Kev and D3. Raw evidence for these six probes, including the ordered menus, responses, package digests, and placement snapshots, is in `runs/systemone-inventory`.

### Other official listings

Nimble V3 has a Windows 9B package under CC BY-NC 4.0. Liquid's D1 3B and D1 Omni 600M also have Windows packages small enough to investigate, under Liquid's license with commercial-use conditions. The downloads above use the permissively licensed candidates. [Nimble V3](https://ollama.com/library/nimble-v3:9b-q4_K_M) · [D1](https://ollama.com/library/d1:3b-q8_0) · [D1 Omni](https://ollama.com/library/d1-omni:600m-q8_0) · [Liquid license](https://huggingface.co/LiquidAI/d1-3B/blob/main/LICENSE)

Perplexity Flash, Strands Decider and AutoTrust's family list Apple MLX packages. The smallest listed Windows packages for Perplexity Decider, Clef and Clef Flash exceed 8 GB before runtime allocations. Availability may change. [Ollama decision catalog](https://ollama.com/search?c=decision) · [Perplexity Flash](https://ollama.com/library/pplx-decider-flash/tags) · [Strands](https://ollama.com/library/strands-decider/tags) · [AutoTrust](https://ollama.com/library/autotrust-jev/tags) · [Perplexity Decider](https://ollama.com/library/pplx-decider/tags) · [Clef](https://ollama.com/library/clef/tags) · [Clef Flash](https://ollama.com/library/clef-flash/tags)
