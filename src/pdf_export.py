
from io import BytesIO
from html.parser import HTMLParser
from xml.sax.saxutils import escape, quoteattr
import os

import markdown

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    HRFlowable,
    PageBreak
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from src.utils import format_final_markdown, BASE_PROJECT_PATH

FONT_DIR = os.path.join(BASE_PROJECT_PATH, "assets")

class ArticleHTMLParser(HTMLParser):
    """Convert Markdown-generated HTML into ReportLab flowables."""

    def __init__(self, story, styles):
        super().__init__(convert_charrefs=True)

        self.story = story
        self.styles = styles
        self.buffer = []
        self.current_block = None
        self.list_stack = []

    def flush(self):
        if not self.buffer:
            return

        content = "".join(self.buffer).strip()
        self.buffer = []

        if not content:
            return

        tag = self.current_block or "p"

        if tag == "li":
            content = "• " + content
            style = self.styles["body"]
        elif tag.startswith("h"):
            style = self.styles.get(tag, self.styles["body"])
        elif tag == "blockquote":
            style = self.styles["quote"]
        elif tag == "pre":
            style = self.styles["code"]
        else:
            style = self.styles["body"]

        self.story.append(Paragraph(content, style))
        self.story.append(Spacer(1, 5))

        self.current_block = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)

        if tag in ("p", "h1", "h2", "h3", "h4", "h5", "h6",
                   "li", "blockquote", "pre"):
            self.flush()
            self.current_block = tag

        elif tag in ("ul", "ol"):
            self.flush()
            self.list_stack.append(tag)

        elif tag in ("strong", "b", "em", "i", "u", "sub", "sup"):
            self.buffer.append(f"<{tag}>")

        elif tag == "code":
            self.buffer.append('<font name="Courier">')

        elif tag == "a":
            href = attrs.get("href", "")
            self.buffer.append(
                f'<link href={quoteattr(href)} color="#2563EB">'
            )

        elif tag == "br":
            self.buffer.append("<br/>")

        elif tag in ("td", "th"):
            self.buffer.append(" | ")
            if tag == "th":
                self.buffer.append("<b>")

        elif tag == "hr":
            self.flush()
            self.story.append(
                HRFlowable(
                    width="100%",
                    thickness=0.5,
                    color=colors.lightgrey,
                    spaceBefore=5,
                    spaceAfter=10
                )
            )

    def handle_endtag(self, tag):
        if tag in ("strong", "b", "em", "i", "u", "sub", "sup"):
            self.buffer.append(f"</{tag}>")

        elif tag == "code":
            self.buffer.append("</font>")

        elif tag == "a":
            self.buffer.append("</link>")

        elif tag == "th":
            self.buffer.append("</b>")

        elif tag in ("p", "h1", "h2", "h3", "h4", "h5", "h6",
                     "li", "blockquote", "pre"):
            self.flush()

        elif tag in ("ul", "ol"):
            self.flush()
            if self.list_stack:
                self.list_stack.pop()

    def handle_data(self, data):
        self.buffer.append(escape(data))

    def close(self):
        super().close()
        self.flush()

def register_fonts():
    fonts = {
        "DejaVuSans": "DejaVuSans.ttf",
        "DejaVuSans-Bold": "DejaVuSans-Bold.ttf",
        "DejaVuSans-Oblique": "DejaVuSans-Oblique.ttf",
        "DejaVuSans-BoldOblique": "DejaVuSans-BoldOblique.ttf",
    }

    for font_name, filename in fonts.items():
        font_path = os.path.join(FONT_DIR, filename)

        if not os.path.exists(font_path):
            raise FileNotFoundError(
                f"Required font not found: {font_path}"
            )

        pdfmetrics.registerFont(
            TTFont(font_name, font_path)
        )

    pdfmetrics.registerFontFamily(
        "DejaVuSans",
        normal="DejaVuSans",
        bold="DejaVuSans-Bold",
        italic="DejaVuSans-Oblique",
        boldItalic="DejaVuSans-BoldOblique"
    )

def build_article_pdf(topic: str, article: str) -> bytes:
    """Generate a PDF containing the article and its source links."""

    # Register DejaVu Sans fonts before creating PDF styles
    register_fonts()

    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        title=topic,
        author="Research Assistant"
    )

    base_styles = getSampleStyleSheet()

    styles = {
        "title": ParagraphStyle(
            "ArticleTitle",
            parent=base_styles["Title"],
            fontName="DejaVuSans-Bold",
            fontSize=20,
            leading=25,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#1E293B"),
            spaceAfter=18
        ),

        "body": ParagraphStyle(
            "ArticleBody",
            parent=base_styles["BodyText"],
            fontName="DejaVuSans",
            fontSize=10,
            leading=15,
            alignment=0,
            spaceAfter=5,
            splitLongWords=1
        ),

        "h1": ParagraphStyle(
            "ArticleH1",
            parent=base_styles["Heading1"],
            fontName="DejaVuSans-Bold",
            fontSize=17,
            leading=21,
            spaceBefore=12,
            spaceAfter=8
        ),

        "h2": ParagraphStyle(
            "ArticleH2",
            parent=base_styles["Heading2"],
            fontName="DejaVuSans-Bold",
            fontSize=14,
            leading=18,
            spaceBefore=10,
            spaceAfter=6
        ),

        "h3": ParagraphStyle(
            "ArticleH3",
            parent=base_styles["Heading3"],
            fontName="DejaVuSans-Bold",
            fontSize=12,
            leading=16,
            spaceBefore=8,
            spaceAfter=5
        ),

        "h4": ParagraphStyle(
            "ArticleH4",
            parent=base_styles["Heading4"],
            fontName="DejaVuSans-Bold",
            fontSize=11,
            leading=14
        ),

        "h5": ParagraphStyle(
            "ArticleH5",
            parent=base_styles["Heading5"],
            fontName="DejaVuSans-Bold",
            fontSize=10,
            leading=13
        ),

        "h6": ParagraphStyle(
            "ArticleH6",
            parent=base_styles["Heading6"],
            fontName="DejaVuSans-Bold",
            fontSize=9,
            leading=12
        ),

        "quote": ParagraphStyle(
            "ArticleQuote",
            parent=base_styles["BodyText"],
            fontName="DejaVuSans",
            fontSize=9,
            leading=13,
            leftIndent=15,
            textColor=colors.HexColor("#475569")
        ),

        "code": ParagraphStyle(
            "ArticleCode",
            parent=base_styles["Code"],
            fontName="DejaVuSans",
            fontSize=8,
            leading=11
        ),

        "source_heading": ParagraphStyle(
            "SourceHeading",
            parent=base_styles["BodyText"],
            fontName="DejaVuSans-Bold",
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#475569"),
            spaceBefore=3,
            spaceAfter=2
        ),

        "source": ParagraphStyle(
            "Source",
            parent=base_styles["BodyText"],
            fontName="DejaVuSans",
            fontSize=7,
            leading=9,
            textColor=colors.HexColor("#2563EB"),
            splitLongWords=1,
            spaceAfter=2
        )
    }

    story = []

    # Article title
    story.append(
        Paragraph(escape(topic), styles["title"])
    )

    story.append(
        HRFlowable(
            width="100%",
            thickness=1,
            color=colors.HexColor("#CBD5E1"),
            spaceAfter=15
        )
    )

    # Get formatted article sections and their sources
    mapped_pieces, mapped_sources = format_final_markdown(
        article=article
    )

    for i, piece in mapped_pieces.items():

        # Convert Markdown to HTML
        html_content = markdown.markdown(
            piece,
            extensions=["extra", "sane_lists"]
        )

        # Convert HTML into ReportLab flowables
        parser = ArticleHTMLParser(story, styles)
        parser.feed(html_content)
        parser.close()

        # Add paragraph-specific source links
        sources = mapped_sources.get(i)

        if sources:
            urls = [
                url.strip()
                for url in sources.splitlines()
                if url.strip()
            ]

            if urls:
                story.append(
                    Paragraph(
                        "Sources:",
                        styles["source_heading"]
                    )
                )

                for url in urls:
                    source_link = (
                        f'<link href={quoteattr(url)} '
                        f'color="#2563EB">{escape(url)}</link>'
                    )

                    story.append(
                        Paragraph(source_link, styles["source"])
                    )

                story.append(Spacer(1, 8))

    # Build PDF
    doc.build(story)

    return buffer.getvalue()
