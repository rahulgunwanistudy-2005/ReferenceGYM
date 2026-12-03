"""Two small synthetic papers that give every operator somewhere to work."""

from engine.docmodel import Doc, parse_jats

LICENSE = "https://creativecommons.org/licenses/by/4.0/"


def _section(title: str, *paragraphs: str) -> str:
    return f"<sec><title>{title}</title>{''.join(f'<p>{p}</p>' for p in paragraphs)}</sec>"


def jats(title: str, abstract: str, *sections: str, license_url: str = LICENSE) -> bytes:
    return f"""<article xmlns:xlink="http://www.w3.org/1999/xlink"><front>
<journal-meta><journal-title-group><journal-title>Test Journal</journal-title></journal-title-group></journal-meta>
<article-meta>
<article-id pub-id-type="pmc">PMC1</article-id><article-id pub-id-type="doi">10.1/test</article-id>
<title-group><article-title>{title}</article-title></title-group>
<contrib-group><contrib contrib-type="author"><name><surname>Doe</surname><given-names>Sam</given-names></name></contrib></contrib-group>
<pub-date><year>2024</year></pub-date>
<permissions><license xlink:href="{license_url}"><license-p>Open.</license-p></license></permissions>
<abstract><p>{abstract}</p></abstract>
</article-meta></front><body>{"".join(sections)}</body></article>""".encode()


SURVEY_XML = jats(
    "Sleep and mood in students: a cross-sectional study",
    "We surveyed 214 students at one university. "
    "Sleep quality was positively associated with mood. "
    "Students with regular bedtimes reported higher wellbeing and concentration scores overall.",
    _section(
        "Introduction", "Sleep matters for learning. Few studies have asked students about it."
    ),
    _section(
        "Methods",
        "This cross-sectional study used an online questionnaire survey. "
        "A total of 214 students completed every item. "
        "The minimum sample size was calculated as 196 respondents for a medium effect. "
        "All scales were scored by two people.",
    ),
    _section(
        "Results",
        "Of the 214 students, 107 (50.0%) were in their first year. "
        "In the pilot group (n = 25, mean = 3.24 errors per page) scores were low. "
        "Sleep quality differed by year, t(48) = 2.75, p = .008. "
        "Students with regular bedtimes reported higher wellbeing and concentration scores than others. "
        "Nothing else was statistically significant.",
        "The result held by gender, F(1, 120) = 8.40, p = .004. Scores varied by course.",
    ),
    _section(
        "Discussion",
        "Sleep quality was positively associated with mood in this sample. "
        "We collected data at one university. "
        "The cross-sectional design cannot establish causality between sleep and mood. "
        "More work is needed.",
    ),
)

TRIAL_XML = jats(
    "Music and memory: a randomised controlled trial",
    "We enrolled 80 adults in a randomised controlled trial. Music improved recall.",
    _section("Introduction", "Music is everywhere. Its effect on recall is unclear."),
    _section(
        "Methods",
        "We recruited 80 adults from a community centre. "
        "Participants were randomly assigned to music or silence using a computer-generated sequence. "
        "Testers recorded every answer by hand. "
        "The outcomes were word recall, reading speed and mental fatigue. "
        "A power analysis in G*Power gave a target of 78 people. "
        "Sessions lasted one hour.",
    ),
    _section(
        "Results",
        "We analysed 80 adults. Word recall rose in the music group, t(78) = 3.10, p = .003. "
        "Mental fatigue was the same in the two groups. "
        "Testers saw no harm.",
        "Reading speed did not change. Nobody left the study.",
    ),
    _section("Discussion", "Music helped recall. The study was short."),
)


def survey() -> Doc:
    return parse_jats(SURVEY_XML)


def trial() -> Doc:
    return parse_jats(TRIAL_XML)
