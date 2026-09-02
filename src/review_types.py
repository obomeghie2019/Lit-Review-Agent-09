"""
Review-type definitions shared by analyze.py and compare.py.

The `id` values must match frontend/src/data/reviewTypes.js exactly, since the
frontend sends this id straight through in the /api/reviews request body.
Each entry carries short prompt-injection guidance so the same extraction/
synthesis pipeline adapts its emphasis to the chosen methodology without
needing a separate code path per review type.
"""

REVIEW_TYPES = {
    "slr": {
        "name": "Systematic Literature Review",
        "analyze_guidance": (
            "This is for a Systematic Literature Review. Be precise about methodology and "
            "sample/dataset details, since inclusion/exclusion rigor depends on them."
        ),
        "compare_guidance": (
            "Write this as a Systematic Literature Review synthesis: be explicit and rigorous "
            "about methodological comparability between papers, and flag where studies are not "
            "directly comparable due to differing methods, populations, or metrics."
        ),
    },
    "meta": {
        "name": "Meta-Analysis",
        "analyze_guidance": (
            "This is for a Meta-Analysis. Prioritize extracting precise quantitative effect "
            "sizes, sample sizes, confidence intervals, and statistical test results if stated. "
            "If a paper reports no poolable quantitative effect size, say so explicitly."
        ),
        "compare_guidance": (
            "Write this as a Meta-Analysis synthesis: focus on which papers report comparable "
            "quantitative effect sizes/metrics that could in principle be pooled, and which "
            "cannot be pooled due to differing metrics, designs, or missing statistics. Do not "
            "compute a pooled effect size yourself — only identify what is/isn't poolable and why."
        ),
    },
    "scoping": {
        "name": "Scoping Review",
        "analyze_guidance": (
            "This is for a Scoping Review. Prioritize breadth: capture the research problem, "
            "context, and type of study accurately, even if depth of methodological detail is limited."
        ),
        "compare_guidance": (
            "Write this as a Scoping Review synthesis: map the breadth of the field covered by "
            "these papers — the range of topics, contexts, populations, and approaches — rather "
            "than evaluating study quality or pooling results."
        ),
    },
    "mapping": {
        "name": "Mapping Review (Systematic Map)",
        "analyze_guidance": (
            "This is for a Mapping Review. Prioritize extracting classifiable characteristics: "
            "study type/design, population, geography/region if stated, and year — these are used "
            "to catalog where evidence clusters."
        ),
        "compare_guidance": (
            "Write this as a Mapping Review synthesis: describe the distribution of the studies "
            "by characteristics (method type, population, timeframe, etc.) and identify where "
            "evidence is dense versus sparse. Do not synthesize findings/conclusions across "
            "studies — a systematic map catalogs coverage, it doesn't answer the research question."
        ),
    },
    "critical": {
        "name": "Critical Review",
        "analyze_guidance": (
            "This is for a Critical Review. Give extra attention and specificity to strengths "
            "and weaknesses — the evaluative quality of the paper's argument and evidence matters "
            "more here than for other review types."
        ),
        "compare_guidance": (
            "Write this as a Critical Review synthesis: evaluate the collective strength of this "
            "body of work, surface contradictions or weak points between papers, and build toward "
            "an assessment of where the field's current thinking is strong or shaky."
        ),
    },
    "narrative": {
        "name": "Narrative / Traditional Review",
        "analyze_guidance": (
            "This is for a Narrative Review. A readable, accurate summary matters more than "
            "exhaustive methodological detail."
        ),
        "compare_guidance": (
            "Write this as a Narrative Review synthesis: prioritize a readable, well-organized "
            "overview of the topic as told through these papers, rather than a rigid protocol-driven "
            "comparison."
        ),
    },
    "qes": {
        "name": "Qualitative Evidence Synthesis",
        "analyze_guidance": (
            "This is for a Qualitative Evidence Synthesis. If this paper is qualitative "
            "(interviews, ethnography, case studies, thematic analysis), prioritize extracting "
            "themes, participant perspectives, and qualitative findings in 'key_result' rather "
            "than a quantitative metric. If the paper is quantitative, note that plainly."
        ),
        "compare_guidance": (
            "Write this as a Qualitative Evidence Synthesis: identify recurring themes, "
            "divergent perspectives, and conceptual patterns across the papers' qualitative "
            "findings, rather than comparing quantitative metrics."
        ),
    },
}


def get_guidance(review_type_id: str, field: str) -> str:
    entry = REVIEW_TYPES.get(review_type_id)
    if not entry:
        return ""
    return entry.get(field, "")
