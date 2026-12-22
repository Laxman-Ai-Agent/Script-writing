# 012 Neuromorphic Chips - facts

| Claim | Source URL(s) | Confidence |
|---|---|---|
| Intel Hala Point (April 2024): 1,152 Loihi 2 chips, up to 1.15 billion neurons, 128 billion synapses, 140,544 cores, max 2,600 W, microwave-oven-size 6U chassis, delivered to Sandia National Laboratories | https://newsroom.intel.com/artificial-intelligence/intel-builds-worlds-largest-neuromorphic-system ; https://theregister.com/2024/04/17/intel_hala_point_neuromorphic/ | high |
| Hala Point is a research prototype; Intel's Mike Davies: "not a general-purpose AI accelerator by any means" | https://theregister.com/2024/04/17/intel_hala_point_neuromorphic/ | high |
| Intel: over 15 TOPS/W on conventional deep networks, but measured on a pruned, sparse network (best-case test) | https://newsroom.intel.com/artificial-intelligence/intel-builds-worlds-largest-neuromorphic-system | high |
| IBM NorthPole (Science, Oct 2023): ~25x more energy efficient, ~22x faster than Nvidia V100 on comparable 12 nm node, image tasks (ResNet-50, YOLOv4); all memory on the chip | https://spectrum.ieee.org/neuromorphic-computing-ibm-northpole ; https://research.ibm.com/blog/northpole-ibm-ai-chip | high |
| NorthPole limit: only works on models that fit its on-chip memory | https://www.theregister.com/2023/10/23/ibm_says_northpole_chip_has/ | high |
| Von Neumann bottleneck = cost of shuffling data back and forth between memory and processor | https://research.ibm.com/blog/northpole-ibm-ai-chip | high |
| IBM TrueNorth (2014, DARPA SyNAPSE): 1 million neurons, 256 million synapses, 70 milliwatts, about a hearing aid | https://news.yale.edu/2017/11/28/new-research-creates-computer-chip-emulates-human-cognition ; https://spectrum.ieee.org/how-ibm-got-brainlike-efficiency-from-the-truenorth-chip | high |
| Carver Mead (Caltech) built the first neuromorphic chips in the late 1980s, incl. a silicon retina, and named them neuromorphic | https://web.stanford.edu/group/brainsinsilicon/blog/our_technology/ ; https://www.technologyreview.com/2013/12/16/174934/thinking-in-silicon/amp/ | medium (exact year varies) |
| Spiking neurons: hold an internal state, send a spike only when it crosses a threshold; nothing happens without input | https://www.electronicdesign.com/technologies/embedded/machine-learning/video/55300958/electronic-design-brainchips-akida-platform-uses-snns-for-low-power-operation | high |
| BrainChip Akida Pico: about 1 milliwatt or less, for small edge devices; licensed by Renesas | https://electronicdesign.com/technologies/embedded/machine-learning/video/55236213/electronic-design-brainchips-akido-pico-neural-processing-unit-uses-little-power-to-handle-machine-learning-models | high |
| Event-based processing: data processed only when meaningful change happens (DVS cameras) | https://www.electronicdesign.com/technologies/embedded/machine-learning/video/55300958/electronic-design-brainchips-akida-platform-uses-snns-for-low-power-operation | high |
| Spiking networks are much harder to train; software / compiler gap | https://arxiv.org/html/2603.26722v1 ; https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12609703/ | high |
| Nature, 23 Jan 2025, "Neuromorphic computing at scale" (Kudithipudi + 23 experts): must move beyond lab proofs; no one-size-fits-all | https://ideas.repec.org/a/nat/nature/v637y2025i8047d10.1038_s41586-024-08253-8.html ; https://today.ucsd.edu/story/scaling-up-neuromorphic-computing-for-more-efficient-and-effective-ai-everywhere-and-anytime | high |
| Steve Furber (co-author): field needs "a killer app"; close to scale for LLMs in neuromorphic form | https://spectrum.ieee.org/neuromorphic-computing-2671121824 | high |
| Human brain ~86 billion neurons, runs on ~20 W | widely cited (Azevedo 2009; used in 002 facts) | high |
