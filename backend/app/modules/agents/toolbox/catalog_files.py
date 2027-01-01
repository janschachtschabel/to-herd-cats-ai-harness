"""The catalog's tools that make files (`catalog.py`): Word documents and Excel
spreadsheets, each with its level and effect, in the order a run offers them."""

from app.core.permissions import Action
from app.modules.agents.toolbox import file_making, file_target
from app.modules.agents.toolbox.base import Effect, ToolSpec
from app.modules.agents.toolbox.file_args import CreateDocumentArgs, CreateSpreadsheetArgs
from app.modules.agents.toolbox.file_writing import create_file

_WHERE = (
    "Without page_id the file goes to the page for files of space_id, by default of the "
    "space you answer in or, alone with the person, of their own space. The result holds "
    "the link to hand on."
)

FILES: tuple[ToolSpec, ...] = (
    ToolSpec(
        "create_document",
        "Make a Word file (.docx) when someone wants a document to download, print or send: "
        "a letter, an offer, a report. content_md is its whole text in Markdown: headings, "
        "bold, italic, lists, task lists, tables, quotes, code, links; no images, no HTML, "
        "no placeholders. The title stands above the text already: do not repeat it. " + _WHERE,
        CreateDocumentArgs,
        create_file,
        2,
        Effect.WRITE,
        file_target.subjects,
        Action.PAGE_EDIT,
        ahead=file_making.document,
    ),
    ToolSpec(
        "create_spreadsheet",
        "Make an Excel file (.xlsx) with 1 to 20 sheets. Each column has a title and a "
        "format: text, plain, number, integer, eur, usd, gbp, chf, percent (0.19 is 19 %), "
        "date (YYYY-MM-DD) or datetime; numbers are numbers, never text with a unit. Row 1 "
        "holds the titles, your rows begin at row 2. A cell beginning with = is a formula "
        'in English with commas, such as =B2*C2, =SUM(D2:D9) or =IF(E2>0,"yes","no"): '
        "calculate with formulas, not by yourself. total: true adds the column's sum below "
        "(total_label names that row). " + _WHERE,
        CreateSpreadsheetArgs,
        create_file,
        2,
        Effect.WRITE,
        file_target.subjects,
        Action.PAGE_EDIT,
        ahead=file_making.spreadsheet,
    ),
)
