// The seven review methodologies the agent supports. `code` is used as the
// accession call-number prefix shown on each drawer card and in the stamp.
export const REVIEW_TYPES = [
  {
    id: "slr",
    code: "SLR",
    name: "Systematic Literature Review",
    description:
      "Exhaustive, protocol-driven search with explicit inclusion/exclusion criteria. Aims for reproducibility and minimal selection bias.",
    bestFor: "Answering a tightly scoped research question with full transparency.",
  },
  {
    id: "meta",
    code: "MA",
    name: "Meta-Analysis",
    description:
      "Statistically pools quantitative results across studies to estimate an overall effect size.",
    bestFor: "Comparable quantitative outcomes across many studies (e.g. trial results).",
  },
  {
    id: "scoping",
    code: "SCR",
    name: "Scoping Review",
    description:
      "Maps the breadth of existing literature on a topic before a narrower question is fixed. Broader inclusion, less depth per source.",
    bestFor: "Exploring an emerging or broad field to identify what's already known.",
  },
  {
    id: "mapping",
    code: "MAP",
    name: "Mapping Review (Systematic Map)",
    description:
      "Catalogs and codes existing research by characteristics (method, population, region, year) to reveal where evidence clusters and gaps sit.",
    bestFor: "Visualizing the distribution of research activity, not synthesizing findings.",
  },
  {
    id: "critical",
    code: "CR",
    name: "Critical Review",
    description:
      "Evaluative synthesis that weighs the quality and contribution of existing work, often building toward a new conceptual model.",
    bestFor: "Building an argument or new framework from the strengths/weaknesses of prior work.",
  },
  {
    id: "narrative",
    code: "NR",
    name: "Narrative / Traditional Review",
    description:
      "Flexible, descriptive synthesis without a fixed protocol. Prioritizes readable synthesis over exhaustive coverage.",
    bestFor: "Background or context sections, expert-style overviews of a topic.",
  },
  {
    id: "qes",
    code: "QES",
    name: "Qualitative Evidence Synthesis",
    description:
      "Synthesizes findings from qualitative studies (interviews, ethnography, case studies) rather than quantitative results.",
    bestFor: "Aggregating themes, experiences, or perspectives across qualitative studies.",
  },
];
