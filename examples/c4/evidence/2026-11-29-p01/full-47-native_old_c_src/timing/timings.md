# Missing Letters · measured execution times

One trial here is one checkpoint on one target in one study, with two or three scheduled conditions. The 47 checkpoints completed 705 such trials and 1,739 scored conditions. The tables give the sum of issue-to-receipt seconds for requests first issued in each trial.

[Every condition and source timestamp (CSV)](timings-by-condition.csv) · [Every target setup, including elapsed span (CSV)](timings-by-setup.csv)

| Initial residency | New requests | Total seconds | Median seconds | Min–max seconds |
|---|---:|---:|---:|---:|
| Cold, first scheduled call after release | 141 | 1317.138 | 5.915 | 2.122–30.993 |
| Warm, checkpoint resident | 1,410 | 817.671 | 0.322 | 0.042–3.458 |

The 1,551 distinct request windows sum to 2,134.809 seconds. Collection took 2,418.595 seconds end to end. Another 283.786 seconds elapsed outside these windows.

The collector timestamped each issue before saving the issuance marker. It timestamped the reply after the local HTTP request returned. For cold calls this includes loading, joining the residency observer and writing its observations. The backend supplied token counts and a choice distribution; it supplied no inference-only or model-load duration. The measured windows exclude subsequent validation, row writes and checkpoint release. The 17 failed load-only operations belong to the earlier startup.

A linked score adds zero new request seconds. The condition CSV gives the source interval and receipt path for each of the 188 links. For an alternative accounting of shared work, the equal-share column divides a source interval equally across the rows it scored. Both ways of allocating time sum to the same total. The setup CSV also measures elapsed time from the first new issue to the last new receipt for each setup, including work between those requests.

## Timing by checkpoint and target

Each cell is the sum of new request windows in seconds, rounded to the nearest millisecond. Setup order determines which target pays for cold loading. REPEAL carries the cold hidden REAL request also used to score REALTY. DISTRESS carries the cold whole word in halves and the cold odd-position request in alternating. The three shared whole words were issued in halves.

### Six-letter deletion

| Checkpoint | REPEAL | REALTY | STALED | SUREST | RELIST | DIALED | SADIST | DISTAL |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `aminroudaki/decisio-gemma-tuned:q4_k_m` | 14.494 | 0.585 | 1.075 | 1.071 | 1.087 | 1.112 | 1.071 | 1.110 |
| `aminroudaki/decisio-gemma:q4_k_m` | 12.704 | 0.557 | 1.144 | 1.115 | 1.120 | 1.203 | 1.162 | 1.124 |
| `aminroudaki/decisio-v3:q4_k_m` | 12.625 | 0.538 | 1.079 | 1.086 | 1.078 | 1.106 | 1.075 | 1.108 |
| `ASymptOmatik/d3-q4_K_M:27b` | 24.874 | 1.505 | 3.043 | 3.018 | 3.019 | 3.031 | 3.032 | 3.071 |
| `clef-flash:9b-q8_0` | 13.465 | 0.680 | 1.371 | 1.345 | 1.359 | 1.381 | 1.371 | 1.351 |
| `d1-omni:600m-bf16` | 3.011 | 0.061 | 0.118 | 0.120 | 0.123 | 0.127 | 0.123 | 0.118 |
| `d1-omni:600m-q8_0` | 2.411 | 0.057 | 0.115 | 0.115 | 0.115 | 0.120 | 0.110 | 0.118 |
| `d1:3b-q8_0` | 4.803 | 0.084 | 0.166 | 0.165 | 0.164 | 0.171 | 0.164 | 0.170 |
| `d3:2b-q8_0` | 4.839 | 0.081 | 0.166 | 0.164 | 0.166 | 0.164 | 0.159 | 0.164 |
| `d3:4b-q8_0` | 6.366 | 0.123 | 0.251 | 0.253 | 0.249 | 0.250 | 0.263 | 0.251 |
| `d3:9b-q8_0` | 13.662 | 0.492 | 0.979 | 0.982 | 0.993 | 0.979 | 0.982 | 0.973 |
| `FrontiersMind/lumma-fev-27b-v2:latest` | 22.964 | 1.416 | 2.859 | 2.871 | 2.849 | 2.841 | 2.837 | 2.839 |
| `FrontiersMind/lumma-fev-4b-v2:latest` | 4.701 | 0.127 | 0.268 | 0.263 | 0.259 | 0.259 | 0.258 | 0.262 |
| `Gabriel382/biolaya-systemone:421m` | 2.272 | 0.061 | 0.118 | 0.121 | 0.124 | 0.118 | 0.121 | 0.119 |
| `hal-x/thx-02:q4_k_m` | 5.177 | 0.130 | 0.265 | 0.264 | 0.259 | 0.267 | 0.271 | 0.264 |
| `hf.co/fxoz/pplx-decider-flash-v1.3-GGUF:Q4_K_M` | 5.767 | 0.131 | 0.255 | 0.252 | 0.260 | 0.273 | 0.249 | 0.256 |
| `kev:0.8b-bf16` | 3.765 | 0.085 | 0.169 | 0.173 | 0.172 | 0.193 | 0.170 | 0.174 |
| `kev:0.8b-q8_0` | 2.960 | 0.082 | 0.164 | 0.162 | 0.172 | 0.157 | 0.156 | 0.161 |
| `kev:4b-bf16` | 11.735 | 0.442 | 0.828 | 0.863 | 0.852 | 0.852 | 0.835 | 0.819 |
| `kev:4b-q4_K_M` | 4.509 | 0.125 | 0.255 | 0.258 | 0.272 | 0.261 | 0.260 | 0.253 |
| `kev:4b-q8_0` | 5.545 | 0.128 | 0.248 | 0.243 | 0.245 | 0.246 | 0.240 | 0.242 |
| `kev:9b-bf16` | 24.294 | 1.040 | 2.080 | 2.067 | 2.065 | 2.068 | 2.074 | 2.070 |
| `kev:9b-q4_K_M` | 6.162 | 0.178 | 0.344 | 0.341 | 0.344 | 0.344 | 0.348 | 0.349 |
| `kev:9b-q8_0` | 11.871 | 0.413 | 0.831 | 0.824 | 0.828 | 0.832 | 0.838 | 0.872 |
| `laya:322m-multilingual-bf16` | 2.810 | 0.053 | 0.103 | 0.104 | 0.110 | 0.108 | 0.111 | 0.105 |
| `laya:421m-english-bf16` | 2.249 | 0.058 | 0.116 | 0.118 | 0.115 | 0.120 | 0.116 | 0.119 |
| `laya:421m-typed-decisions-bf16` | 2.213 | 0.057 | 0.119 | 0.120 | 0.098 | 0.119 | 0.120 | 0.112 |
| `milkey/jad:7b-a1b-Q8_0` | 10.159 | 0.328 | 0.661 | 0.679 | 0.657 | 0.655 | 0.655 | 0.653 |
| `mrscratchcat22/aurelis:2b-v1.5` | 3.904 | 0.140 | 0.279 | 0.279 | 0.275 | 0.279 | 0.277 | 0.276 |
| `mrscratchcat22/aurelis:2b-v7` | 3.892 | 0.152 | 0.277 | 0.275 | 0.279 | 0.275 | 0.279 | 0.281 |
| `mrscratchcat22/aurelis:2b-v8` | 3.892 | 0.139 | 0.277 | 0.295 | 0.328 | 0.289 | 0.281 | 0.283 |
| `nimble-v3:9b-bf16` | 25.789 | 2.065 | 4.127 | 4.180 | 4.112 | 4.133 | 4.113 | 4.141 |
| `nimble-v3:9b-q4_K_M` | 6.350 | 0.337 | 0.683 | 0.649 | 0.668 | 0.654 | 0.649 | 0.643 |
| `nimble-v3:9b-q8_0` | 13.380 | 0.818 | 1.637 | 1.613 | 1.619 | 1.616 | 1.624 | 1.685 |
| `nimble:9b-bf16` | 25.225 | 2.067 | 4.094 | 4.106 | 4.124 | 4.112 | 4.135 | 4.122 |
| `nimble:9b-q4_K_M` | 6.341 | 0.327 | 0.646 | 0.659 | 0.652 | 0.647 | 0.645 | 0.649 |
| `nimble:9b-q8_0` | 13.125 | 0.817 | 1.641 | 1.635 | 1.640 | 1.652 | 1.650 | 1.653 |
| `pplx-decider:27b-q4_K_M` | 25.933 | 1.509 | 3.013 | 3.005 | 3.010 | 3.016 | 3.057 | 3.032 |
| `tev1:0.8b-bf16` | 3.465 | 0.109 | 0.221 | 0.214 | 0.225 | 0.212 | 0.215 | 0.220 |
| `tev1:0.8b-q8_0` | 2.883 | 0.100 | 0.188 | 0.194 | 0.193 | 0.200 | 0.184 | 0.187 |
| `tev1:4b-bf16` | 11.388 | 0.839 | 1.670 | 1.659 | 1.675 | 1.669 | 1.707 | 1.708 |
| `tev1:4b-q4_K_M` | 4.469 | 0.251 | 0.490 | 0.505 | 0.500 | 0.502 | 0.510 | 0.506 |
| `tev1:4b-q8_0` | 5.681 | 0.242 | 0.483 | 0.490 | 0.493 | 0.487 | 0.480 | 0.493 |
| `turintech/clef-artemis:iq4_xs` | 21.432 | 1.658 | 3.278 | 3.284 | 3.307 | 3.292 | 3.310 | 3.323 |
| `turintech/clef-flash-artemis:iq4_xs` | 6.108 | 0.308 | 0.624 | 0.617 | 0.617 | 0.621 | 0.607 | 0.606 |
| `turintech/kev-27b-artemis:iq4_xs` | 19.249 | 1.131 | 2.258 | 2.262 | 2.262 | 2.271 | 2.273 | 2.274 |
| `turintech/pplx-decider-27b-artemis:q4_k_s` | 20.387 | 1.290 | 2.571 | 2.579 | 2.562 | 2.567 | 2.568 | 2.572 |

### Eight-letter halves

| Checkpoint | DISTRESS | PROMPTED | BRUSHING |
|---|---:|---:|---:|
| `aminroudaki/decisio-gemma-tuned:q4_k_m` | 12.706 | 2.253 | 2.264 |
| `aminroudaki/decisio-gemma:q4_k_m` | 13.456 | 2.408 | 2.403 |
| `aminroudaki/decisio-v3:q4_k_m` | 13.064 | 2.286 | 2.322 |
| `ASymptOmatik/d3-q4_K_M:27b` | 27.650 | 5.118 | 5.105 |
| `clef-flash:9b-q8_0` | 14.678 | 2.702 | 2.685 |
| `d1-omni:600m-bf16` | 3.104 | 0.205 | 0.205 |
| `d1-omni:600m-q8_0` | 2.506 | 0.189 | 0.187 |
| `d1:3b-q8_0` | 4.946 | 0.306 | 0.302 |
| `d3:2b-q8_0` | 5.085 | 0.282 | 0.266 |
| `d3:4b-q8_0` | 6.609 | 0.470 | 0.459 |
| `d3:9b-q8_0` | 14.112 | 1.657 | 1.679 |
| `FrontiersMind/lumma-fev-27b-v2:latest` | 24.397 | 4.834 | 4.876 |
| `FrontiersMind/lumma-fev-4b-v2:latest` | 4.420 | 0.484 | 0.477 |
| `Gabriel382/biolaya-systemone:421m` | 2.335 | 0.188 | 0.195 |
| `hal-x/thx-02:q4_k_m` | 5.138 | 0.499 | 0.486 |
| `hf.co/fxoz/pplx-decider-flash-v1.3-GGUF:Q4_K_M` | 5.672 | 0.494 | 0.482 |
| `kev:0.8b-bf16` | 3.621 | 0.435 | 0.309 |
| `kev:0.8b-q8_0` | 3.060 | 0.401 | 0.279 |
| `kev:4b-bf16` | 12.239 | 1.479 | 1.380 |
| `kev:4b-q4_K_M` | 4.457 | 0.574 | 0.499 |
| `kev:4b-q8_0` | 5.466 | 0.592 | 0.480 |
| `kev:9b-bf16` | 24.008 | 3.477 | 3.400 |
| `kev:9b-q4_K_M` | 6.406 | 0.774 | 0.709 |
| `kev:9b-q8_0` | 12.449 | 1.511 | 1.416 |
| `laya:322m-multilingual-bf16` | 2.878 | 0.167 | 0.155 |
| `laya:421m-english-bf16` | 2.280 | 0.189 | 0.184 |
| `laya:421m-typed-decisions-bf16` | 2.272 | 0.188 | 0.191 |
| `milkey/jad:7b-a1b-Q8_0` | 10.556 | 1.207 | 1.212 |
| `mrscratchcat22/aurelis:2b-v1.5` | 4.246 | 0.646 | 0.648 |
| `mrscratchcat22/aurelis:2b-v7` | 4.269 | 0.659 | 0.650 |
| `mrscratchcat22/aurelis:2b-v8` | 4.253 | 0.656 | 0.652 |
| `nimble-v3:9b-bf16` | 28.141 | 7.404 | 7.447 |
| `nimble-v3:9b-q4_K_M` | 6.903 | 1.538 | 1.509 |
| `nimble-v3:9b-q8_0` | 13.949 | 3.156 | 3.161 |
| `nimble:9b-bf16` | 27.597 | 7.390 | 7.404 |
| `nimble:9b-q4_K_M` | 6.902 | 1.515 | 1.524 |
| `nimble:9b-q8_0` | 13.700 | 3.138 | 3.142 |
| `pplx-decider:27b-q4_K_M` | 27.233 | 5.096 | 5.088 |
| `tev1:0.8b-bf16` | 3.616 | 0.437 | 0.439 |
| `tev1:0.8b-q8_0` | 2.989 | 0.383 | 0.374 |
| `tev1:4b-bf16` | 13.478 | 3.784 | 3.795 |
| `tev1:4b-q4_K_M` | 5.121 | 1.193 | 1.208 |
| `tev1:4b-q8_0` | 5.978 | 1.128 | 1.153 |
| `turintech/clef-artemis:iq4_xs` | 24.293 | 6.904 | 6.918 |
| `turintech/clef-flash-artemis:iq4_xs` | 6.778 | 1.556 | 1.546 |
| `turintech/kev-27b-artemis:iq4_xs` | 20.553 | 3.985 | 3.898 |
| `turintech/pplx-decider-27b-artemis:q4_k_s` | 22.438 | 4.372 | 4.358 |

### Eight-letter alternating

| Checkpoint | DISTRESS | PROMPTED | BRUSHING | EARNINGS |
|---|---:|---:|---:|---:|
| `aminroudaki/decisio-gemma-tuned:q4_k_m` | 11.781 | 1.558 | 1.533 | 2.333 |
| `aminroudaki/decisio-gemma:q4_k_m` | 12.862 | 1.574 | 1.545 | 2.352 |
| `aminroudaki/decisio-v3:q4_k_m` | 12.201 | 1.530 | 1.488 | 2.269 |
| `ASymptOmatik/d3-q4_K_M:27b` | 25.052 | 3.463 | 3.391 | 5.103 |
| `clef-flash:9b-q8_0` | 13.622 | 1.818 | 1.768 | 2.671 |
| `d1-omni:600m-bf16` | 3.009 | 0.135 | 0.136 | 0.204 |
| `d1-omni:600m-q8_0` | 2.416 | 0.123 | 0.121 | 0.185 |
| `d1:3b-q8_0` | 4.782 | 0.193 | 0.187 | 0.283 |
| `d3:2b-q8_0` | 4.807 | 0.194 | 0.182 | 0.269 |
| `d3:4b-q8_0` | 6.479 | 0.310 | 0.301 | 0.468 |
| `d3:9b-q8_0` | 13.726 | 1.120 | 1.112 | 1.703 |
| `FrontiersMind/lumma-fev-27b-v2:latest` | 23.280 | 3.266 | 3.234 | 4.863 |
| `FrontiersMind/lumma-fev-4b-v2:latest` | 4.214 | 0.316 | 0.314 | 0.475 |
| `Gabriel382/biolaya-systemone:421m` | 2.247 | 0.121 | 0.123 | 0.189 |
| `hal-x/thx-02:q4_k_m` | 4.902 | 0.318 | 0.318 | 0.485 |
| `hf.co/fxoz/pplx-decider-flash-v1.3-GGUF:Q4_K_M` | 5.454 | 0.322 | 0.319 | 0.478 |
| `kev:0.8b-bf16` | 3.503 | 0.227 | 0.214 | 0.315 |
| `kev:0.8b-q8_0` | 2.891 | 0.194 | 0.207 | 0.288 |
| `kev:4b-bf16` | 11.814 | 0.922 | 0.926 | 1.381 |
| `kev:4b-q4_K_M` | 4.548 | 0.330 | 0.328 | 0.500 |
| `kev:4b-q8_0` | 5.551 | 0.319 | 0.315 | 0.494 |
| `kev:9b-bf16` | 23.435 | 2.266 | 2.258 | 3.412 |
| `kev:9b-q4_K_M` | 6.203 | 0.464 | 0.467 | 0.692 |
| `kev:9b-q8_0` | 11.968 | 0.942 | 0.947 | 1.429 |
| `laya:322m-multilingual-bf16` | 2.834 | 0.113 | 0.097 | 0.163 |
| `laya:421m-english-bf16` | 2.185 | 0.125 | 0.124 | 0.185 |
| `laya:421m-typed-decisions-bf16` | 2.213 | 0.127 | 0.128 | 0.187 |
| `milkey/jad:7b-a1b-Q8_0` | 10.156 | 0.803 | 0.806 | 1.220 |
| `mrscratchcat22/aurelis:2b-v1.5` | 4.029 | 0.438 | 0.434 | 0.656 |
| `mrscratchcat22/aurelis:2b-v7` | 4.005 | 0.431 | 0.434 | 0.683 |
| `mrscratchcat22/aurelis:2b-v8` | 4.046 | 0.440 | 0.431 | 0.657 |
| `nimble-v3:9b-bf16` | 34.451 | 5.209 | 5.187 | 7.752 |
| `nimble-v3:9b-q4_K_M` | 6.742 | 1.034 | 1.031 | 1.567 |
| `nimble-v3:9b-q8_0` | 13.520 | 2.353 | 2.364 | 3.380 |
| `nimble:9b-bf16` | 25.941 | 5.160 | 5.159 | 7.724 |
| `nimble:9b-q4_K_M` | 7.191 | 1.047 | 1.021 | 1.532 |
| `nimble:9b-q8_0` | 13.204 | 2.360 | 2.347 | 3.386 |
| `pplx-decider:27b-q4_K_M` | 25.251 | 3.448 | 3.392 | 5.105 |
| `tev1:0.8b-bf16` | 3.498 | 0.298 | 0.297 | 0.476 |
| `tev1:0.8b-q8_0` | 2.874 | 0.258 | 0.254 | 0.386 |
| `tev1:4b-bf16` | 12.314 | 2.591 | 2.592 | 3.853 |
| `tev1:4b-q4_K_M` | 4.717 | 0.838 | 0.825 | 1.225 |
| `tev1:4b-q8_0` | 5.660 | 0.783 | 0.784 | 1.177 |
| `turintech/clef-artemis:iq4_xs` | 22.506 | 4.640 | 4.605 | 6.905 |
| `turintech/clef-flash-artemis:iq4_xs` | 6.256 | 1.049 | 1.025 | 1.542 |
| `turintech/kev-27b-artemis:iq4_xs` | 19.623 | 2.600 | 2.624 | 3.950 |
| `turintech/pplx-decider-27b-artemis:q4_k_s` | 20.683 | 2.948 | 2.907 | 4.359 |

## Warm and cold requests per checkpoint

Each checkpoint supplied three cold calls and 30 warm calls. Every checkpoint saw the same schedule. Times reflect this machine, the served checkpoint configuration and these menus.

| Checkpoint | Cold median (s) | Warm median (s) | All 33 new requests (s) |
|---|---:|---:|---:|
| `aminroudaki/decisio-gemma-tuned:q4_k_m` | 11.183 | 0.746 | 56.035 |
| `aminroudaki/decisio-gemma:q4_k_m` | 12.089 | 0.764 | 56.730 |
| `aminroudaki/decisio-v3:q4_k_m` | 11.528 | 0.737 | 54.853 |
| `ASymptOmatik/d3-q4_K_M:27b` | 23.358 | 1.688 | 119.477 |
| `clef-flash:9b-q8_0` | 12.789 | 0.881 | 62.268 |
| `d1-omni:600m-bf16` | 2.950 | 0.067 | 10.800 |
| `d1-omni:600m-q8_0` | 2.351 | 0.061 | 8.887 |
| `d1:3b-q8_0` | 4.714 | 0.093 | 16.884 |
| `d3:2b-q8_0` | 4.757 | 0.088 | 16.990 |
| `d3:4b-q8_0` | 6.300 | 0.150 | 23.100 |
| `d3:9b-q8_0` | 13.171 | 0.551 | 55.150 |
| `FrontiersMind/lumma-fev-27b-v2:latest` | 21.540 | 1.604 | 110.228 |
| `FrontiersMind/lumma-fev-4b-v2:latest` | 4.096 | 0.154 | 17.096 |
| `Gabriel382/biolaya-systemone:421m` | 2.201 | 0.061 | 8.452 |
| `hal-x/thx-02:q4_k_m` | 4.809 | 0.158 | 19.043 |
| `hf.co/fxoz/pplx-decider-flash-v1.3-GGUF:Q4_K_M` | 5.349 | 0.158 | 20.664 |
| `kev:0.8b-bf16` | 3.417 | 0.101 | 13.525 |
| `kev:0.8b-q8_0` | 2.805 | 0.093 | 11.335 |
| `kev:4b-bf16` | 11.324 | 0.456 | 47.366 |
| `kev:4b-q4_K_M` | 4.329 | 0.163 | 17.430 |
| `kev:4b-q8_0` | 5.344 | 0.157 | 20.353 |
| `kev:9b-bf16` | 22.287 | 1.123 | 100.016 |
| `kev:9b-q4_K_M` | 5.939 | 0.228 | 24.126 |
| `kev:9b-q8_0` | 11.492 | 0.467 | 47.969 |
| `laya:322m-multilingual-bf16` | 2.769 | 0.054 | 9.910 |
| `laya:421m-english-bf16` | 2.154 | 0.061 | 8.283 |
| `laya:421m-typed-decisions-bf16` | 2.152 | 0.061 | 8.265 |
| `milkey/jad:7b-a1b-Q8_0` | 9.755 | 0.400 | 40.407 |
| `mrscratchcat22/aurelis:2b-v1.5` | 3.809 | 0.214 | 16.806 |
| `mrscratchcat22/aurelis:2b-v7` | 3.795 | 0.211 | 16.840 |
| `mrscratchcat22/aurelis:2b-v8` | 3.811 | 0.215 | 16.921 |
| `nimble-v3:9b-bf16` | 23.710 | 2.286 | 148.252 |
| `nimble-v3:9b-q4_K_M` | 5.994 | 0.491 | 30.957 |
| `nimble-v3:9b-q8_0` | 12.401 | 0.978 | 65.876 |
| `nimble:9b-bf16` | 23.149 | 2.276 | 138.361 |
| `nimble:9b-q4_K_M` | 6.008 | 0.491 | 31.299 |
| `nimble:9b-q8_0` | 12.091 | 0.977 | 65.090 |
| `pplx-decider:27b-q4_K_M` | 23.814 | 1.689 | 120.188 |
| `tev1:0.8b-bf16` | 3.345 | 0.144 | 13.941 |
| `tev1:0.8b-q8_0` | 2.742 | 0.124 | 11.647 |
| `tev1:4b-bf16` | 10.948 | 1.259 | 64.723 |
| `tev1:4b-q4_K_M` | 4.300 | 0.393 | 22.860 |
| `tev1:4b-q8_0` | 5.269 | 0.375 | 25.511 |
| `turintech/clef-artemis:iq4_xs` | 19.789 | 2.293 | 119.656 |
| `turintech/clef-flash-artemis:iq4_xs` | 5.738 | 0.510 | 29.861 |
| `turintech/kev-27b-artemis:iq4_xs` | 18.052 | 1.293 | 91.216 |
| `turintech/pplx-decider-27b-artemis:q4_k_s` | 19.222 | 1.445 | 99.160 |

Source SHA-256 of `records.zip` is `aabb94a99dbd3f8f37a682f1dd4337b5ff714ff91868de9fdbad7c8806a9b47d`.
