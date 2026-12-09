"""A9: CardDemo programs bound through their files, and the stratum's sites."""

from __future__ import annotations

import shutil
from decimal import Decimal as D
from types import SimpleNamespace

import pytest

from cobol_archaeologist import detect, mutate, prove, stratum
from cobol_archaeologist.bind import Binding, RecordInterface
from cobol_archaeologist.corpus import Corpus
from cobol_archaeologist.layout import Item, load, parse_pic, store

CARDDEMO = Corpus("carddemo")
needs_carddemo = pytest.mark.skipif(
    not CARDDEMO.available(), reason="run scripts/fetch_corpora.sh"
)
needs_cobc = pytest.mark.skipif(shutil.which("cobc") is None, reason="cobc not on PATH")


def _binding(name: str) -> Binding:
    return Binding.load(detect.BINDINGS / f"{name}.json")


def test_store_and_load_a_signed_display_number():
    item = Item(5, "AMT", 1, pic=parse_pic("S9(09)V99"))
    assert store(item, D("-400.00")) == b"0000004000p"
    assert store(item, D("12.5")) == b"00000001250"
    assert load(item, b"0000004000p") == D("-400.00")
    with pytest.raises(ValueError):
        store(item, D("1000000000.00"))


def test_the_stratum_is_the_corpus_bindings():
    assert stratum.bound() == ["CBACT04C", "CBTRN02C"]
    assert all(_binding(n).corpus == "carddemo" for n in stratum.bound())


@needs_carddemo
def test_record_lines_set_fields_in_shipped_rows():
    face = RecordInterface(_binding("CBACT04C"))
    x = {
        "outstanding": D("1000.00"),
        "payments": D("400.00"),
        "refunds": D(0),
        "reversals": D("99.99"),
        "rate_pct": D("1.25"),
    }
    lines = face.lines(x)
    assert [line[:30] for line in lines] == [
        "TCATBAL-FILE:00000000001010001",
        "TCATBAL-FILE:00000000001020001",
        "TCATBAL-FILE:00000000001050001",
        "TCATBAL-FILE:00000000001060001",
    ]
    assert [line[30:41] for line in lines] == [
        "00000100000",
        "0000004000p",
        "00000000000",
        "0000000999y",
    ]
    with pytest.raises(ValueError):  # TRAN-CAT-BAL holds nine whole digits
        face.lines({**x, "outstanding": D("1000000000.00")})


@needs_carddemo
@needs_cobc
def test_cbtrn02c_posts_up_to_the_limit_and_no_further():
    t = prove.target(_binding("CBTRN02C"), None, CARDDEMO.include)
    limit = D("5000.00")
    for balance, posted in [(limit, True), (limit + D("0.01"), False)]:
        x = t.binding.complete(
            t.rule, {"projected_balance": balance, "credit_limit": limit}
        )
        seen = t.interface.execute(t.build, t.interface.lines(x))
        assert not seen.abended
        assert seen.outputs == {"posted": posted}


@needs_carddemo
@needs_cobc
def test_cbact04c_charges_interest_without_netting_payments():
    t = prove.target(_binding("CBACT04C"), None, CARDDEMO.include)
    x = t.binding.complete(
        t.rule,
        {
            "outstanding": D("1000.00"),
            "payments": D("400.00"),
            "refunds": D("100.00"),
            "reversals": D(0),
        },
    )
    seen = t.interface.execute(t.build, t.interface.lines(x))
    # 15% a year on 1000 of purchases less 100 of refunds; the payment earns 0%.
    assert seen.outputs == {"interest": D("11.25")}
    assert t.rule.breaks_every_reading(x, seen.outputs)  # at most 6.25 allowed


def test_an_edit_on_a_continuation_line_is_reached_with_its_statement():
    # CBACT04C 464-465: COMPUTE ... / 1200 over two lines; traces show 464.
    units = [
        SimpleNamespace(line_start=464, line_end=465),
        SimpleNamespace(line_start=460, line_end=470),  # a container around it
    ]
    m = mutate.Mutant("CR", "CBACT04C.cbl", 465, 465, "", "")
    assert stratum._reached(m, units, {464})
    assert not stratum._reached(m, units, {470})
    assert stratum._reached(mutate.Mutant("CR", "X", 480, 480, "", ""), units, {480})


def _plant(tmp_path, name: str, old: str, new: str):
    program = detect.program_of(name)
    text = program.read_text(encoding="utf-8")
    assert text.count(old) == 1
    (tmp_path / program.name).write_text(text.replace(old, new), encoding="utf-8")
    return tmp_path / program.name


@needs_carddemo
@needs_cobc
def test_a_planted_over_limit_margin_is_found(tmp_path):
    # Not an A6 edit, so no stratum site is run: posting up to 100.00 over.
    program = _plant(
        tmp_path,
        "CBTRN02C",
        "IF ACCT-CREDIT-LIMIT >= WS-TEMP-BAL      ",
        "IF ACCT-CREDIT-LIMIT + 100 >= WS-TEMP-BAL",
    )
    limit = D("5000.00")
    xs = [
        {"projected_balance": D(b), "credit_limit": limit}
        for b in ("5000.00", "5000.01", "5100.00", "5100.01")
    ]
    found = [f for f in stratum.detected("CBTRN02C", program, xs).findings if f.proven]
    assert [f.inputs["projected_balance"] for f in found] == [D("5000.01")]


@needs_carddemo
@needs_cobc
def test_a_planted_rate_is_found_beside_the_base_defect(tmp_path):
    # The base already fails whenever a payment is made; the planted rate
    # (a year of 10 months) must show on an input the base passes.
    program = _plant(tmp_path, "CBACT04C", ") / 1200", ") / 1000")
    zero = D(0)
    xs = [
        {"outstanding": D("1000.00"), "payments": p, "refunds": zero, "reversals": zero}
        for p in (D("400.00"), zero)
    ]
    found = [f for f in stratum.detected("CBACT04C", program, xs).findings if f.proven]
    assert len(found) == 1
    assert found[0].inputs["payments"] == zero
    assert found[0].outputs == {"interest": D("15.00")}
