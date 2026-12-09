"""Source pointers the parser returns.

Every line number refers to the original source file, never to preprocessed
or copybook-expanded text.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class SourceRef(BaseModel):
    """A range of original source lines; line_end is inclusive."""

    program: str
    paragraph: str | None = None
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)


class ParagraphSpan(BaseModel):
    name: str
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)


class LineMapEntry(BaseModel):
    """A range of expanded lines and the original file and line it came from."""

    expanded_start: int = Field(ge=1)
    expanded_end: int = Field(ge=1)
    source_file: str
    source_line_start: int = Field(ge=1)
