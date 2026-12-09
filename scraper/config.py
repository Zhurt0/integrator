"""Fixed search protocol. Edit here; every run uses exactly this list so runs are comparable."""

# Jobindex.dk free-text queries (quoted = exact phrase). Danish + English.
JOBINDEX_QUERIES = [
    '"forward deployed"',
    '"deployment strategist"',
    '"AI implementation"',
    '"AI-implementering"',
    '"AI integration"',
    '"AI consultant"',
    '"AI-konsulent"',
    '"AI konsulent"',
    '"applied AI"',
    '"AI engineer"',
    '"AI agents"',
    '"solutions engineer" AI',
]
JOBINDEX_MAX_PAGES = 5          # 20 results/page

# A posting is flagged relevant=1 if title matches this (case-insensitive).
RELEVANT_TITLE = (
    r"forward[\s-]*deploy|deployment strateg|ai[\s-]*(implement|integrat|konsulent|consultant|transformation)"
    r"|applied ai|ai[\s-]*engineer|ai[\s-]*agent|agentic|solutions? engineer|genai|llm"
)

# Stricter filter for big vendors: only deployment-type roles.
FDE_TITLE = r"forward[\s-]*deploy|deployment strateg|deployed engineer"

# Company job boards tracked directly (public ATS JSON feeds).
# track = "all" -> every job (integrators); "relevant" -> RELEVANT_TITLE; "fde" -> FDE_TITLE only.
ATS_BOARDS = [
    # company,            ats,          token,            track
    ("Heyra",             "workable",   "heyra-io",       "all"),
    ("Intellishore",      "greenhouse", "intellishoredk", "all"),
    ("ElevenLabs",        "ashby",      "elevenlabs",     "fde"),
    # ("Palantir", "lever", "palantir", "fde"),  # global FDE archetype; off: outside Nordic scope
]

THEHUB = True                    # thehub.io: fetch all active jobs, keep relevant titles
REQUEST_DELAY_S = 4
USER_AGENT = "Mozilla/5.0 (compatible; academic-research-crawler)"
