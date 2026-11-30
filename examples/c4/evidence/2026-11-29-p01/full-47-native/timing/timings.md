# Missing Letters · measured execution times

One trial here is one checkpoint on one target in one study, with two or three scheduled conditions. The 47 checkpoints completed 705 such trials and 1,739 scored conditions. The tables give the sum of issue-to-receipt seconds for requests first issued in each trial.

[Every condition and source timestamp (CSV)](timings-by-condition.csv) · [Every target setup, including elapsed span (CSV)](timings-by-setup.csv)

| Initial residency | New requests | Total seconds | Median seconds | Min–max seconds |
|---|---:|---:|---:|---:|
| Cold, first scheduled call after release | 141 | 1868.354 | 8.378 | 2.497–45.700 |
| Warm, checkpoint resident | 1,410 | 783.755 | 0.298 | 0.028–2.559 |

The 1,551 distinct request windows sum to 2,652.109 seconds. Collection took 2,830.216 seconds end to end. Another 178.107 seconds elapsed outside these windows.

The collector timestamped each issue before saving the issuance marker. It timestamped the reply after the local HTTP request returned. For cold calls this includes loading, joining the residency observer and writing its observations. The backend supplied token counts and a choice distribution; it supplied no inference-only or model-load duration. The measured windows exclude subsequent validation, row writes and checkpoint release.

A linked score adds zero new request seconds. The condition CSV gives the source interval and receipt path for each of the 188 links. For an alternative accounting of shared work, the equal-share column divides a source interval equally across the rows it scored. Both ways of allocating time sum to the same total. The setup CSV also measures elapsed time from the first new issue to the last new receipt for each setup, including work between those requests.

## Timing by checkpoint and target

Each cell is the sum of new request windows in seconds, rounded to the nearest millisecond. Setup order determines which target pays for cold loading. REPEAL carries the cold hidden REAL request also used to score REALTY. DISTRESS carries the cold whole word in halves and the cold odd-position request in alternating. The three shared whole words were issued in halves.

### Six-letter deletion

| Checkpoint | REPEAL | REALTY | STALED | SUREST | RELIST | DIALED | SADIST | DISTAL |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `aminroudaki/decisio-gemma-tuned:q4_k_m` | 25.183 | 0.530 | 1.053 | 1.037 | 1.068 | 1.119 | 1.048 | 1.048 |
| `aminroudaki/decisio-gemma:q4_k_m` | 15.955 | 0.556 | 1.098 | 1.100 | 1.092 | 1.127 | 1.114 | 1.132 |
| `aminroudaki/decisio-v3:q4_k_m` | 26.430 | 0.528 | 1.051 | 1.063 | 1.071 | 1.106 | 1.076 | 1.063 |
| `ASymptOmatik/d3-q4_K_M:27b` | 32.516 | 1.486 | 2.974 | 2.978 | 2.977 | 2.978 | 2.974 | 2.982 |
| `clef-flash:9b-q8_0` | 33.409 | 0.662 | 1.331 | 1.321 | 1.320 | 1.298 | 1.294 | 1.303 |
| `d1-omni:600m-bf16` | 3.276 | 0.038 | 0.080 | 0.079 | 0.072 | 0.076 | 0.071 | 0.070 |
| `d1-omni:600m-q8_0` | 2.934 | 0.033 | 0.073 | 0.067 | 0.069 | 0.068 | 0.104 | 0.090 |
| `d1:3b-q8_0` | 6.357 | 0.063 | 0.123 | 0.123 | 0.122 | 0.127 | 0.127 | 0.142 |
| `d3:2b-q8_0` | 5.652 | 0.058 | 0.119 | 0.118 | 0.120 | 0.113 | 0.143 | 0.116 |
| `d3:4b-q8_0` | 8.495 | 0.101 | 0.203 | 0.203 | 0.198 | 0.200 | 0.202 | 0.215 |
| `d3:9b-q8_0` | 16.107 | 0.469 | 0.951 | 0.952 | 0.946 | 0.965 | 0.949 | 0.964 |
| `FrontiersMind/lumma-fev-27b-v2:latest` | 28.740 | 1.411 | 2.832 | 2.834 | 2.804 | 2.819 | 2.848 | 2.823 |
| `FrontiersMind/lumma-fev-4b-v2:latest` | 5.376 | 0.106 | 0.212 | 0.208 | 0.214 | 0.212 | 0.219 | 0.208 |
| `Gabriel382/biolaya-systemone:421m` | 2.636 | 0.035 | 0.071 | 0.070 | 0.073 | 0.077 | 0.073 | 0.070 |
| `hal-x/thx-02:q4_k_m` | 6.552 | 0.112 | 0.224 | 0.219 | 0.214 | 0.214 | 0.214 | 0.221 |
| `hf.co/fxoz/pplx-decider-flash-v1.3-GGUF:Q4_K_M` | 6.779 | 0.108 | 0.215 | 0.207 | 0.209 | 0.205 | 0.208 | 0.229 |
| `kev:0.8b-bf16` | 4.139 | 0.067 | 0.139 | 0.123 | 0.122 | 0.117 | 0.122 | 0.124 |
| `kev:0.8b-q8_0` | 3.558 | 0.060 | 0.124 | 0.128 | 0.116 | 0.112 | 0.112 | 0.115 |
| `kev:4b-bf16` | 16.015 | 0.379 | 0.760 | 0.760 | 0.759 | 0.762 | 0.770 | 0.769 |
| `kev:4b-q4_K_M` | 5.480 | 0.106 | 0.207 | 0.213 | 0.204 | 0.205 | 0.205 | 0.206 |
| `kev:4b-q8_0` | 7.379 | 0.099 | 0.195 | 0.195 | 0.201 | 0.204 | 0.201 | 0.193 |
| `kev:9b-bf16` | 30.400 | 1.009 | 2.036 | 2.037 | 2.052 | 2.042 | 2.040 | 2.041 |
| `kev:9b-q4_K_M` | 8.625 | 0.158 | 0.335 | 0.309 | 0.299 | 0.308 | 0.306 | 0.304 |
| `kev:9b-q8_0` | 15.969 | 0.398 | 0.805 | 0.828 | 0.815 | 0.821 | 0.795 | 0.800 |
| `laya:322m-multilingual-bf16` | 3.341 | 0.030 | 0.063 | 0.067 | 0.061 | 0.061 | 0.059 | 0.061 |
| `laya:421m-english-bf16` | 2.587 | 0.035 | 0.072 | 0.072 | 0.071 | 0.075 | 0.074 | 0.075 |
| `laya:421m-typed-decisions-bf16` | 2.601 | 0.037 | 0.073 | 0.094 | 0.072 | 0.077 | 0.076 | 0.071 |
| `milkey/jad:7b-a1b-Q8_0` | 13.911 | 0.315 | 0.635 | 0.629 | 0.627 | 0.621 | 0.621 | 0.617 |
| `mrscratchcat22/aurelis:2b-v1.5` | 5.392 | 0.123 | 0.242 | 0.267 | 0.246 | 0.245 | 0.253 | 0.258 |
| `mrscratchcat22/aurelis:2b-v7` | 5.627 | 0.125 | 0.248 | 0.249 | 0.256 | 0.255 | 0.244 | 0.241 |
| `mrscratchcat22/aurelis:2b-v8` | 5.648 | 0.128 | 0.252 | 0.255 | 0.246 | 0.245 | 0.241 | 0.261 |
| `nimble-v3:9b-bf16` | 34.003 | 2.082 | 4.120 | 4.122 | 4.119 | 4.118 | 4.153 | 4.195 |
| `nimble-v3:9b-q4_K_M` | 8.759 | 0.319 | 0.624 | 0.625 | 0.621 | 0.630 | 0.620 | 0.612 |
| `nimble-v3:9b-q8_0` | 17.231 | 0.816 | 1.615 | 1.622 | 1.609 | 1.622 | 1.609 | 1.617 |
| `nimble:9b-bf16` | 47.777 | 2.069 | 4.078 | 4.091 | 4.110 | 4.103 | 4.110 | 4.060 |
| `nimble:9b-q4_K_M` | 9.212 | 0.306 | 0.604 | 0.605 | 0.598 | 0.604 | 0.616 | 0.599 |
| `nimble:9b-q8_0` | 16.145 | 0.793 | 1.599 | 1.601 | 1.572 | 1.577 | 1.569 | 1.593 |
| `pplx-decider:27b-q4_K_M` | 35.266 | 1.477 | 2.952 | 2.958 | 2.959 | 2.988 | 3.033 | 2.976 |
| `tev1:0.8b-bf16` | 4.625 | 0.086 | 0.169 | 0.167 | 0.171 | 0.168 | 0.166 | 0.171 |
| `tev1:0.8b-q8_0` | 3.507 | 0.070 | 0.149 | 0.140 | 0.138 | 0.141 | 0.141 | 0.141 |
| `tev1:4b-bf16` | 14.846 | 0.826 | 1.626 | 1.614 | 1.627 | 1.640 | 1.622 | 1.652 |
| `tev1:4b-q4_K_M` | 5.626 | 0.223 | 0.463 | 0.455 | 0.446 | 0.449 | 0.461 | 0.481 |
| `tev1:4b-q8_0` | 7.216 | 0.211 | 0.442 | 0.426 | 0.425 | 0.468 | 0.495 | 0.443 |
| `turintech/clef-artemis:iq4_xs` | 26.561 | 1.614 | 3.205 | 3.204 | 3.214 | 3.217 | 3.217 | 3.217 |
| `turintech/clef-flash-artemis:iq4_xs` | 13.415 | 0.281 | 0.562 | 0.559 | 0.562 | 0.571 | 0.568 | 0.563 |
| `turintech/kev-27b-artemis:iq4_xs` | 24.243 | 1.111 | 2.230 | 2.216 | 2.240 | 2.234 | 2.242 | 2.266 |
| `turintech/pplx-decider-27b-artemis:q4_k_s` | 27.085 | 1.264 | 2.557 | 2.520 | 2.534 | 2.519 | 2.514 | 2.536 |

### Eight-letter halves

| Checkpoint | DISTRESS | PROMPTED | BRUSHING |
|---|---:|---:|---:|
| `aminroudaki/decisio-gemma-tuned:q4_k_m` | 25.520 | 2.279 | 2.263 |
| `aminroudaki/decisio-gemma:q4_k_m` | 16.702 | 2.267 | 2.265 |
| `aminroudaki/decisio-v3:q4_k_m` | 27.328 | 2.198 | 2.200 |
| `ASymptOmatik/d3-q4_K_M:27b` | 34.765 | 5.016 | 5.016 |
| `clef-flash:9b-q8_0` | 33.428 | 2.590 | 2.601 |
| `d1-omni:600m-bf16` | 3.409 | 0.139 | 0.136 |
| `d1-omni:600m-q8_0` | 3.060 | 0.117 | 0.120 |
| `d1:3b-q8_0` | 6.443 | 0.212 | 0.212 |
| `d3:2b-q8_0` | 6.015 | 0.206 | 0.206 |
| `d3:4b-q8_0` | 9.014 | 0.403 | 0.389 |
| `d3:9b-q8_0` | 17.322 | 1.594 | 1.588 |
| `FrontiersMind/lumma-fev-27b-v2:latest` | 29.673 | 4.754 | 4.740 |
| `FrontiersMind/lumma-fev-4b-v2:latest` | 5.530 | 0.401 | 0.400 |
| `Gabriel382/biolaya-systemone:421m` | 2.597 | 0.122 | 0.117 |
| `hal-x/thx-02:q4_k_m` | 6.448 | 0.415 | 0.407 |
| `hf.co/fxoz/pplx-decider-flash-v1.3-GGUF:Q4_K_M` | 6.997 | 0.426 | 0.408 |
| `kev:0.8b-bf16` | 4.146 | 0.346 | 0.234 |
| `kev:0.8b-q8_0` | 3.394 | 0.319 | 0.209 |
| `kev:4b-bf16` | 16.514 | 1.397 | 1.312 |
| `kev:4b-q4_K_M` | 5.706 | 0.504 | 0.429 |
| `kev:4b-q8_0` | 7.308 | 0.501 | 0.404 |
| `kev:9b-bf16` | 31.386 | 3.399 | 3.319 |
| `kev:9b-q4_K_M` | 8.754 | 0.700 | 0.622 |
| `kev:9b-q8_0` | 15.486 | 1.449 | 1.349 |
| `laya:322m-multilingual-bf16` | 3.303 | 0.090 | 0.090 |
| `laya:421m-english-bf16` | 2.608 | 0.118 | 0.132 |
| `laya:421m-typed-decisions-bf16` | 2.653 | 0.115 | 0.115 |
| `milkey/jad:7b-a1b-Q8_0` | 13.293 | 1.135 | 1.131 |
| `mrscratchcat22/aurelis:2b-v1.5` | 5.431 | 0.585 | 0.582 |
| `mrscratchcat22/aurelis:2b-v7` | 5.383 | 0.585 | 0.583 |
| `mrscratchcat22/aurelis:2b-v8` | 5.629 | 0.582 | 0.588 |
| `nimble-v3:9b-bf16` | 36.334 | 7.295 | 7.286 |
| `nimble-v3:9b-q4_K_M` | 9.430 | 1.441 | 1.442 |
| `nimble-v3:9b-q8_0` | 17.501 | 3.087 | 3.093 |
| `nimble:9b-bf16` | 49.432 | 7.286 | 7.276 |
| `nimble:9b-q4_K_M` | 9.103 | 1.441 | 1.443 |
| `nimble:9b-q8_0` | 17.075 | 3.089 | 3.099 |
| `pplx-decider:27b-q4_K_M` | 35.003 | 4.993 | 4.990 |
| `tev1:0.8b-bf16` | 4.530 | 0.361 | 0.361 |
| `tev1:0.8b-q8_0` | 3.362 | 0.305 | 0.312 |
| `tev1:4b-bf16` | 16.857 | 3.712 | 3.724 |
| `tev1:4b-q4_K_M` | 6.334 | 1.133 | 1.134 |
| `tev1:4b-q8_0` | 7.881 | 1.059 | 1.074 |
| `turintech/clef-artemis:iq4_xs` | 29.902 | 6.798 | 6.807 |
| `turintech/clef-flash-artemis:iq4_xs` | 14.257 | 1.481 | 1.465 |
| `turintech/kev-27b-artemis:iq4_xs` | 25.901 | 3.944 | 3.862 |
| `turintech/pplx-decider-27b-artemis:q4_k_s` | 28.103 | 4.282 | 4.284 |

### Eight-letter alternating

| Checkpoint | DISTRESS | PROMPTED | BRUSHING | EARNINGS |
|---|---:|---:|---:|---:|
| `aminroudaki/decisio-gemma-tuned:q4_k_m` | 24.680 | 1.470 | 1.466 | 2.193 |
| `aminroudaki/decisio-gemma:q4_k_m` | 15.104 | 1.540 | 1.506 | 2.302 |
| `aminroudaki/decisio-v3:q4_k_m` | 26.303 | 1.494 | 1.447 | 2.212 |
| `ASymptOmatik/d3-q4_K_M:27b` | 32.178 | 3.375 | 3.328 | 4.995 |
| `clef-flash:9b-q8_0` | 32.496 | 1.746 | 1.729 | 2.589 |
| `d1-omni:600m-bf16` | 3.612 | 0.089 | 0.090 | 0.134 |
| `d1-omni:600m-q8_0` | 2.978 | 0.081 | 0.079 | 0.118 |
| `d1:3b-q8_0` | 6.325 | 0.147 | 0.142 | 0.216 |
| `d3:2b-q8_0` | 5.938 | 0.143 | 0.132 | 0.202 |
| `d3:4b-q8_0` | 8.935 | 0.257 | 0.258 | 0.395 |
| `d3:9b-q8_0` | 17.223 | 1.072 | 1.048 | 1.590 |
| `FrontiersMind/lumma-fev-27b-v2:latest` | 28.083 | 3.205 | 3.163 | 4.753 |
| `FrontiersMind/lumma-fev-4b-v2:latest` | 5.440 | 0.273 | 0.265 | 0.406 |
| `Gabriel382/biolaya-systemone:421m` | 2.551 | 0.080 | 0.080 | 0.116 |
| `hal-x/thx-02:q4_k_m` | 6.314 | 0.271 | 0.266 | 0.420 |
| `hf.co/fxoz/pplx-decider-flash-v1.3-GGUF:Q4_K_M` | 6.882 | 0.275 | 0.271 | 0.415 |
| `kev:0.8b-bf16` | 4.063 | 0.156 | 0.156 | 0.237 |
| `kev:0.8b-q8_0` | 3.227 | 0.147 | 0.144 | 0.214 |
| `kev:4b-bf16` | 16.081 | 0.873 | 0.878 | 1.312 |
| `kev:4b-q4_K_M` | 5.549 | 0.286 | 0.281 | 0.426 |
| `kev:4b-q8_0` | 7.158 | 0.283 | 0.272 | 0.402 |
| `kev:9b-bf16` | 30.557 | 2.196 | 2.201 | 3.331 |
| `kev:9b-q4_K_M` | 8.475 | 0.416 | 0.416 | 0.616 |
| `kev:9b-q8_0` | 15.260 | 0.891 | 0.894 | 1.348 |
| `laya:322m-multilingual-bf16` | 3.222 | 0.063 | 0.060 | 0.098 |
| `laya:421m-english-bf16` | 2.535 | 0.080 | 0.082 | 0.115 |
| `laya:421m-typed-decisions-bf16` | 2.593 | 0.079 | 0.078 | 0.117 |
| `milkey/jad:7b-a1b-Q8_0` | 12.865 | 0.758 | 0.753 | 1.133 |
| `mrscratchcat22/aurelis:2b-v1.5` | 5.225 | 0.392 | 0.389 | 0.600 |
| `mrscratchcat22/aurelis:2b-v7` | 5.161 | 0.390 | 0.391 | 0.585 |
| `mrscratchcat22/aurelis:2b-v8` | 5.439 | 0.394 | 0.384 | 0.589 |
| `nimble-v3:9b-bf16` | 34.616 | 5.094 | 5.116 | 7.614 |
| `nimble-v3:9b-q4_K_M` | 8.832 | 0.975 | 0.980 | 1.463 |
| `nimble-v3:9b-q8_0` | 17.386 | 2.310 | 2.317 | 3.331 |
| `nimble:9b-bf16` | 47.657 | 5.092 | 5.081 | 7.582 |
| `nimble:9b-q4_K_M` | 9.129 | 0.986 | 0.978 | 1.471 |
| `nimble:9b-q8_0` | 16.699 | 2.295 | 2.307 | 3.295 |
| `pplx-decider:27b-q4_K_M` | 33.422 | 3.379 | 3.326 | 5.003 |
| `tev1:0.8b-bf16` | 4.264 | 0.257 | 0.246 | 0.381 |
| `tev1:0.8b-q8_0` | 3.214 | 0.212 | 0.210 | 0.311 |
| `tev1:4b-bf16` | 15.143 | 2.543 | 2.543 | 3.772 |
| `tev1:4b-q4_K_M` | 5.972 | 0.783 | 0.783 | 1.164 |
| `tev1:4b-q8_0` | 7.541 | 0.737 | 0.735 | 1.100 |
| `turintech/clef-artemis:iq4_xs` | 27.662 | 4.609 | 4.534 | 6.796 |
| `turintech/clef-flash-artemis:iq4_xs` | 13.676 | 0.994 | 0.976 | 1.463 |
| `turintech/kev-27b-artemis:iq4_xs` | 24.659 | 2.550 | 2.585 | 3.850 |
| `turintech/pplx-decider-27b-artemis:q4_k_s` | 26.671 | 2.902 | 2.855 | 4.297 |

## Warm and cold requests per checkpoint

Each checkpoint supplied three cold calls and 30 warm calls. Every checkpoint saw the same schedule. Times reflect this machine, the served checkpoint configuration and these menus.

| Checkpoint | Cold median (s) | Warm median (s) | All 33 new requests (s) |
|---|---:|---:|---:|
| `aminroudaki/decisio-gemma-tuned:q4_k_m` | 23.989 | 0.727 | 91.958 |
| `aminroudaki/decisio-gemma:q4_k_m` | 15.127 | 0.745 | 64.861 |
| `aminroudaki/decisio-v3:q4_k_m` | 25.851 | 0.721 | 96.571 |
| `ASymptOmatik/d3-q4_K_M:27b` | 31.015 | 1.663 | 140.539 |
| `clef-flash:9b-q8_0` | 31.655 | 0.858 | 119.114 |
| `d1-omni:600m-bf16` | 3.318 | 0.044 | 11.371 |
| `d1-omni:600m-q8_0` | 2.939 | 0.039 | 9.991 |
| `d1:3b-q8_0` | 6.293 | 0.070 | 20.881 |
| `d3:2b-q8_0` | 5.868 | 0.066 | 19.279 |
| `d3:4b-q8_0` | 8.755 | 0.128 | 29.470 |
| `d3:9b-q8_0` | 16.248 | 0.524 | 63.737 |
| `FrontiersMind/lumma-fev-27b-v2:latest` | 26.503 | 1.576 | 125.483 |
| `FrontiersMind/lumma-fev-4b-v2:latest` | 5.265 | 0.132 | 19.473 |
| `Gabriel382/biolaya-systemone:421m` | 2.519 | 0.038 | 8.767 |
| `hal-x/thx-02:q4_k_m` | 6.172 | 0.133 | 22.512 |
| `hf.co/fxoz/pplx-decider-flash-v1.3-GGUF:Q4_K_M` | 6.717 | 0.135 | 23.833 |
| `kev:0.8b-bf16` | 3.981 | 0.078 | 14.292 |
| `kev:0.8b-q8_0` | 3.250 | 0.070 | 11.979 |
| `kev:4b-bf16` | 15.644 | 0.433 | 59.341 |
| `kev:4b-q4_K_M` | 5.403 | 0.140 | 20.008 |
| `kev:4b-q8_0` | 7.037 | 0.133 | 24.996 |
| `kev:9b-bf16` | 29.299 | 1.098 | 120.045 |
| `kev:9b-q4_K_M` | 8.344 | 0.202 | 30.642 |
| `kev:9b-q8_0` | 14.811 | 0.443 | 57.909 |
| `laya:322m-multilingual-bf16` | 3.242 | 0.031 | 10.668 |
| `laya:421m-english-bf16` | 2.530 | 0.038 | 8.731 |
| `laya:421m-typed-decisions-bf16` | 2.562 | 0.038 | 8.852 |
| `milkey/jad:7b-a1b-Q8_0` | 12.539 | 0.376 | 49.044 |
| `mrscratchcat22/aurelis:2b-v1.5` | 5.044 | 0.191 | 20.230 |
| `mrscratchcat22/aurelis:2b-v7` | 4.995 | 0.191 | 20.324 |
| `mrscratchcat22/aurelis:2b-v8` | 5.246 | 0.191 | 20.880 |
| `nimble-v3:9b-bf16` | 31.900 | 2.248 | 164.266 |
| `nimble-v3:9b-q4_K_M` | 8.441 | 0.464 | 37.373 |
| `nimble-v3:9b-q8_0` | 16.280 | 0.958 | 76.767 |
| `nimble:9b-bf16` | 45.121 | 2.245 | 203.803 |
| `nimble:9b-q4_K_M` | 8.638 | 0.465 | 37.695 |
| `nimble:9b-q8_0` | 15.343 | 0.959 | 74.310 |
| `pplx-decider:27b-q4_K_M` | 31.751 | 1.659 | 144.725 |
| `tev1:0.8b-bf16` | 4.290 | 0.119 | 16.122 |
| `tev1:0.8b-q8_0` | 3.150 | 0.101 | 12.353 |
| `tev1:4b-bf16` | 14.014 | 1.232 | 73.745 |
| `tev1:4b-q4_K_M` | 5.570 | 0.375 | 25.907 |
| `tev1:4b-q8_0` | 7.138 | 0.350 | 30.254 |
| `turintech/clef-artemis:iq4_xs` | 25.325 | 2.261 | 134.559 |
| `turintech/clef-flash-artemis:iq4_xs` | 13.187 | 0.486 | 51.394 |
| `turintech/kev-27b-artemis:iq4_xs` | 23.338 | 1.270 | 106.134 |
| `turintech/pplx-decider-27b-artemis:q4_k_s` | 25.240 | 1.423 | 116.923 |

Source SHA-256 of `records.zip` is `cbcec57239242f0e8f064cc722a284204ce68ae33f287bceef6665abf1f49049`.
