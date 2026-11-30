# Research log: RISC-V tensor coprocessor, super high performance

Status: **INCOMPLETE** (datasheets 6 of 10 by the script, fewer by manual qualification; papers 11 of 10).
Log date: 2026-11-30. Language of research: English. Report not yet written.

## Question and scope (R-001)
Which architectures and features from Arm and other architectures can be applied to a RISC-V tensor coprocessor to approach very high sustained performance? Target block: the CV-X-IF tensor coprocessor specified in `doc/tensor_coprocessor/VLSIT_TENSOR_COPROCESSOR_HDS.md`.
Scope areas chosen by the user: matrix and tensor instruction set with host coupling; compute microarchitecture; memory and data movement; edge neural-processing-unit (NPU) product comparison.
Unresolved inputs: target process and corner, target model and shapes, sustained-throughput target.

## Source mode (R-026)
Mode A: user documents first, search only for the gap. The user supplied no documents (0 of 10 datasheets, 0 of 10 papers), so a supplementary search was proposed and approved on 2026-11-30.

## Protocol (R-005)
- Search date: 2026-11-30. Date limit: 2016 to 2026. Language: English.
- Search tool: general web search (US-only index, snippets only; no full text was read at search time).
- Datasheet inclusion: manufacturer or standards-body document, one distinct product family each, with architecture or microarchitecture content, directly accessible without credentials.
- Paper inclusion: peer-reviewed venue (ISCA, MICRO, HPCA, DAC, ICCAD, DATE, IEEE journals), full text directly accessible; a preprint of a peer-reviewed work is counted once with the published venue recorded.
- Exclusions: duplicate revisions, translations, mirrors, marketing pages, documents behind a form, login or non-disclosure agreement.
- Access basis for every retained file: `open-access` as directly downloadable; the license notice is "Not stated; review source notice". Files stay inside this folder and are not to be redistributed (R-018).

### Queries run
Datasheets: `Arm Ethos-U85 technical reference manual`; `Arm Scalable Matrix Extension SME2 ZA tile`; `Intel AMX programming reference`; `SiFive Intelligence X280 datasheet`; `Synopsys ARC NPX6 datasheet`; `NVIDIA NVDLA hardware architectural specification`; `Tenstorrent Blackhole Tensix`; `AMD Versal AI Engine AM009`; `Google Coral Edge TPU datasheet`; `Hailo-8 datasheet`; `CEVA NeuPro-M datasheet`; `Andes NX27V datasheet`; `NVIDIA H100 datasheet`; `NVIDIA Jetson AGX Orin datasheet`; `Cadence Tensilica NeuroEdge Neo NPU`; `Graphcore IPU Mk2`.
Papers: `Gemmini DAC 2021`; `TPU ISCA 2017`; `Ara TVLSI`; `Dual-side sparse tensor core / MICRO 2021 sparse tensor core`; `SpAtten HPCA 2021`; `DFX MICRO 2022`; `Eyeriss ISCA 2016 / v2`; `RISC-V matrix extension outer product`; `Spatz ICCAD 2022`; `SIGMA / Sparse-TPU HPCA 2020`; `A3 / ELSA / FACT attention accelerator`.

## Retained and rejected downloads
| ID | Item | Result |
|---|---|---|
| D3 | Synopsys ARC NPX6 datasheet | Retained, 41 KB; very short, may be too thin to assess features |
| D4 | NVIDIA H100 | First URL returned an HTML landing page: **removed**. Retained H100 PCIe datasheet PB-11133-001 v02 instead |
| D5 | NVIDIA Jetson AGX Orin technical brief | Retained; brief may be thin |
| D6 | Arm Ethos-U85 Technical Overview 102684 | Retained (PDF saved with a `.bin` extension); issue number to confirm |
| D9 | NVDLA hardware architectural specification | Retained as an HTML page |
| D11 | Intel programming reference 319433-063 | Retained as **context only** (instruction-set reference, not a product datasheet); counted by the script but not counted manually |
| D1 | Google Coral datasheets | HTTP 404 on both candidate URLs: not retained |
| D2 | Hailo-8 datasheet | HTTP 403 for a script client: not retained, no workaround attempted |
| D7 | Tenstorrent Blackhole | Specifications page is a script redirect and the markdown source returned 404; the index source retrieved was an installation guide: **removed**, not retained |
| D8 | AMD Versal AI Engine AM009 | Only a 3 KB script shell was returned: **removed** |
| D10 | Graphcore C600 | TLS handshake failure: not retained |
| D12 | Arm SME Programmer's Guide | HTTP 404: not retained |
| P3 | Ara (TVLSI 2020) | Bologna copy failed TLS verification (not bypassed); retained arXiv full text of the same work |
| P5 | MX (DATE 2024) | Bologna copy failed TLS verification (not bypassed); retained arXiv full text of the same work |
| P10, P11 | Eyeriss ISCA 2016, JSSC 2017 | HTTP 404 at the author-hosted URLs: not retained |
| P1, P2, P4, P6, P7, P8, P9, P12, P13 | Remaining approved papers | Retained |

## Known gaps
- Datasheet families with no open datasheet found: SiFive X280/XM, CEVA NeuPro-M, Andes NX27V, Cadence Neo/NeuroEdge.
- Datasheet families found but not retrievable by the script: Coral Edge TPU, Hailo-8, Graphcore Mk2, AMD Versal AI Engine (PDF), Tenstorrent Blackhole, Arm SME.
- Not yet verified: whether the retained PDFs are the intended revision, relevant page ranges, and the peer-review status stated by each repository copy.
- Preprint-versus-published differences: P1, P2, P3, P4, P5, P8, P9 are arXiv full texts of peer-reviewed works and may differ from the published text.

## Next
Decide how to close the datasheet shortfall (at least four more distinct product families with retained documents), then extract features and write the report.
