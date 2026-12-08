"""Source pointers and the shapes the parser and static analysis return.

Every line number refers to the original source file, never to preprocessed
or copybook-expanded text.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class NodeRef(BaseModel):
    """One paragraph in one program: a call-graph node."""

    program: str
    paragraph: str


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


class DefUseSite(BaseModel):
    kind: str = Field(pattern="^(def|use)$")
    ref: SourceRef
    statement_kind: str  # MOVE / COMPUTE / IF / VALUE-clause / ...
    excerpt: str = ""


class VariableTrace(BaseModel):
    variable: str
    scoped_program: str | None = None  # None: every program
    sites: list[DefUseSite]


class SliceStatement(BaseModel):
    ref: SourceRef
    text: str


class Slice(BaseModel):
    variable: str
    scoped_program: str | None = None  # None: every program
    statements: list[SliceStatement]
    paragraphs: list[NodeRef]
    is_interprocedural: bool
