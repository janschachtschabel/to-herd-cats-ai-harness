"""The fixed parts of a Word file (spec 2027-01-01): styles under Word's own names, so
that its navigation, its table of contents and a company's own template work with them,
A4 with 2.5 cm margins, page numbers in the footer."""

from typing import Literal

type Language = Literal["de", "en"]

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
R = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
TEXT_WIDTH = 9070  # between the margins, in twentieths of a point
LEVELS = 9  # of a list, all that Word knows
STEP = 425  # a list's or quote's indent per level

_TAGS = {"de": "de-DE", "en": "en-GB"}
_OFFICE = "http://schemas.openxmlformats.org/officeDocument/2006"
_PACKAGE = "http://schemas.openxmlformats.org/package/2006"
_WORD = "application/vnd.openxmlformats-officedocument.wordprocessingml"

CONTENT_TYPES = (
    f'{HEAD}<Types xmlns="{_PACKAGE}/content-types">'
    '<Default Extension="rels" '
    'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/>'
    f'<Override PartName="/word/document.xml" ContentType="{_WORD}.document.main+xml"/>'
    f'<Override PartName="/word/styles.xml" ContentType="{_WORD}.styles+xml"/>'
    f'<Override PartName="/word/numbering.xml" ContentType="{_WORD}.numbering+xml"/>'
    f'<Override PartName="/word/settings.xml" ContentType="{_WORD}.settings+xml"/>'
    f'<Override PartName="/word/footer1.xml" ContentType="{_WORD}.footer+xml"/>'
    '<Override PartName="/docProps/core.xml" '
    'ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
    "</Types>"
)
ROOT_RELATIONS = (
    f'{HEAD}<Relationships xmlns="{_PACKAGE}/relationships">'
    f'<Relationship Id="rId1" Type="{_OFFICE}/relationships/officeDocument" '
    'Target="word/document.xml"/>'
    f'<Relationship Id="rId2" Type="{_PACKAGE}/relationships/metadata/core-properties" '
    'Target="docProps/core.xml"/></Relationships>'
)
SETTINGS = (
    f'{HEAD}<w:settings {W}><w:defaultTabStop w:val="709"/><w:compat>'
    '<w:compatSetting w:name="compatibilityMode" '
    'w:uri="http://schemas.microsoft.com/office/word" w:val="15"/>'
    "</w:compat></w:settings>"
)
FOOTER = (
    f'{HEAD}<w:ftr {W}><w:p><w:pPr><w:pStyle w:val="Footer"/></w:pPr>'
    '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
    '<w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
    '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r>'
    '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>'
)
SECTION = (
    '<w:sectPr><w:footerReference w:type="default" r:id="rId4"/>'
    '<w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1418" w:right="1418" '
    'w:bottom="1418" w:left="1418" w:header="709" w:footer="709" w:gutter="0"/></w:sectPr>'
)
LINK_TYPE = f"{_OFFICE}/relationships/hyperlink"


def relations(links: list[str]) -> str:
    """The document's parts and the addresses it links to, written already as XML."""
    parts = ("styles", "numbering", "settings")
    own = "".join(
        f'<Relationship Id="rId{at}" Type="{_OFFICE}/relationships/{name}" Target="{name}.xml"/>'
        for at, name in enumerate(parts, start=1)
    )
    own += f'<Relationship Id="rId4" Type="{_OFFICE}/relationships/footer" Target="footer1.xml"/>'
    return (
        f'{HEAD}<Relationships xmlns="{_PACKAGE}/relationships">{own}{"".join(links)}'
        "</Relationships>"
    )


def numbering(starts: list[int]) -> str:
    """One bulleted list (number 1) and one numbered list per start, so that each counts
    for itself (numbers from 2)."""
    signs = ("•", "–", "▪")
    bullets = "".join(_level(at, "bullet", signs[at % 3]) for at in range(LEVELS))
    numbers = "".join(_level(at, "decimal", f"%{at + 1}.") for at in range(LEVELS))
    lists = "".join(
        f'<w:num w:numId="{at}"><w:abstractNumId w:val="1"/>'
        + "".join(
            f'<w:lvlOverride w:ilvl="{level}"><w:startOverride w:val="{start}"/></w:lvlOverride>'
            for level in range(LEVELS)
        )
        + "</w:num>"
        for at, start in enumerate(starts, start=2)
    )
    return (
        f"{HEAD}<w:numbering {W}>"
        f'<w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="hybridMultilevel"/>'
        f'{bullets}</w:abstractNum><w:abstractNum w:abstractNumId="1">'
        f'<w:multiLevelType w:val="hybridMultilevel"/>{numbers}</w:abstractNum>'
        f'<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>{lists}</w:numbering>'
    )


def _level(at: int, kind: str, text: str) -> str:
    return (
        f'<w:lvl w:ilvl="{at}"><w:start w:val="1"/><w:numFmt w:val="{kind}"/>'
        f'<w:lvlText w:val="{text}"/><w:lvlJc w:val="left"/><w:pPr>'
        f'<w:ind w:left="{STEP * (at + 1)}" w:hanging="{STEP}"/></w:pPr></w:lvl>'
    )


def styles(language: Language) -> str:
    return (
        f"{HEAD}<w:styles {W}><w:docDefaults><w:rPrDefault><w:rPr>"
        '<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:eastAsia="Calibri" w:cs="Calibri"/>'
        f'<w:sz w:val="22"/><w:szCs w:val="22"/><w:lang w:val="{_TAGS[language]}"/>'
        "</w:rPr></w:rPrDefault><w:pPrDefault><w:pPr>"
        '<w:spacing w:after="120" w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault>'
        "</w:docDefaults>"
        '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/>'
        "<w:qFormat/></w:style>"
        '<w:style w:type="character" w:default="1" w:styleId="DefaultParagraphFont">'
        '<w:name w:val="Default Paragraph Font"/><w:semiHidden/></w:style>'
        '<w:style w:type="table" w:default="1" w:styleId="TableNormal">'
        '<w:name w:val="Normal Table"/><w:semiHidden/><w:tblPr><w:tblInd w:w="0" '
        'w:type="dxa"/></w:tblPr></w:style>'
        + _paragraph("Title", "Title", '<w:spacing w:after="240"/>', _look(44, "1F3552"))
        + "".join(_heading(level) for level in range(1, 7))
        + _paragraph("ListParagraph", "List Paragraph", '<w:spacing w:after="60"/>')
        + _paragraph(
            "Quote",
            "Quote",
            '<w:pBdr><w:left w:val="single" w:sz="18" w:space="8" w:color="B8C4D6"/></w:pBdr>',
            '<w:i/><w:color w:val="44546A"/>',
        )
        + _paragraph(
            "CodeBlock",
            "Code Block",
            '<w:shd w:val="clear" w:color="auto" w:fill="F3F4F6"/>'
            '<w:spacing w:after="160" w:line="240" w:lineRule="auto"/>',
            _CODE_LOOK,
        )
        + _paragraph("TableText", "Table Text", '<w:spacing w:before="40" w:after="40"/>')
        + _paragraph("Footer", "footer", '<w:jc w:val="center"/>', '<w:sz w:val="18"/>')
        + '<w:style w:type="character" w:styleId="Code"><w:name w:val="Code"/>'
        f'<w:rPr>{_CODE_LOOK}<w:shd w:val="clear" w:color="auto" w:fill="F3F4F6"/></w:rPr>'
        '</w:style><w:style w:type="character" w:styleId="Hyperlink">'
        '<w:name w:val="Hyperlink"/><w:rPr><w:color w:val="0563C1"/><w:u w:val="single"/>'
        "</w:rPr></w:style></w:styles>"
    )


_CODE_LOOK = (
    '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/><w:noProof/>'
    '<w:sz w:val="19"/>'
)


def _look(size: int, colour: str) -> str:
    return f'<w:b/><w:color w:val="{colour}"/><w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'


def _heading(level: int) -> str:
    size = (32, 27, 24, 22, 22, 22)[level - 1]
    return _paragraph(
        f"Heading{level}",
        f"heading {level}",
        f'<w:keepNext/><w:keepLines/><w:spacing w:before="{360 - 40 * level}" w:after="100"/>'
        f'<w:outlineLvl w:val="{level - 1}"/>',
        _look(size, "1F3552"),
    )


def _paragraph(style: str, name: str, paragraph: str, run: str = "") -> str:
    looks = f"<w:rPr>{run}</w:rPr>" if run else ""
    return (
        f'<w:style w:type="paragraph" w:styleId="{style}"><w:name w:val="{name}"/>'
        f'<w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>'
        f"<w:pPr>{paragraph}</w:pPr>{looks}</w:style>"
    )
