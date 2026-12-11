from decimal import Decimal

import pytest

from cobol_archaeologist import mainframe as m
from cobol_archaeologist.layout import Item, Pic, decode


def item(digits, scale=0, signed=False, kind="9", usage="DISPLAY"):
    return Item(1, "F", 0, pic=Pic(kind, digits, scale, signed), usage=usage)


def test_zoned_numbers():
    assert m.zoned(item(5, 2), "10.01").rstrip() == "01001"
    assert m.zoned(item(4), "3").rstrip() == "0003"
    assert m.zoned(item(5, 2, signed=True), "12.34").rstrip() == "0123D"
    assert m.zoned(item(5, 2, signed=True), "-12.30").rstrip() == "0123}"
    assert m.zoned(item(3, signed=True), "0").rstrip() == "00{"
    assert len(m.zoned(item(4), "3")) == m.RECORD


def test_zoned_refuses():
    with pytest.raises(ValueError):
        m.zoned(item(3), "-1")
    with pytest.raises(ValueError):
        m.zoned(item(3, 1), "1.25")
    with pytest.raises(ValueError):
        m.zoned(item(3), "1000")
    with pytest.raises(ValueError):
        m.zoned(item(5, usage="COMP-3"), "1")
    with pytest.raises(ValueError):
        m.zoned(item(81, kind="X"), "A")


def test_zoned_text():
    assert m.zoned(item(3, kind="X"), "N").rstrip() == "N"


def test_unpunch_reads_as_gnucobol_decode():
    signed = item(5, 2, signed=True)
    for value in ["12.34", "-12.30", "0", "-0.01"]:
        text = m.unpunch(m.zoned(signed, value)[:5])
        assert decode(signed, text) == Decimal(value)
    assert m.unpunch("00123") == "00123"


DISPLAY = {
    "charge": {
        "label": "CHARGE: ",
        "field": "C",
        "pic": {"kind": "9", "digits": 7, "scale": 2, "signed": True},
    },
    "flag": {"label": "BO: ", "field": "B", "pic": None},
}


def test_outputs_match_across_compilers():
    gnu = m.outputs(DISPLAY, "CHARGE: 0001234-\nBO: Y\n")
    ibm = m.outputs(DISPLAY, " CHARGE: 000123M\nBO: Y  \n", ibm=True)
    assert gnu == ibm == {"charge": "-12.34", "flag": "Y"}


def test_split_and_compare(tmp_path):
    data = {
        "programs": [
            {"program": "X", "excluded": "reads files"},
            {
                "program": "LONGNAME9",
                "member": "LONGNAM9",
                "rejects": ["ERR"],
                "display": DISPLAY,
                "cases": [
                    {
                        "case": 1,
                        "kind": "finding",
                        "outputs": {"charge": "1.00"},
                        "rejected": False,
                    },
                    {
                        "case": 2,
                        "kind": "sweep",
                        "outputs": {"charge": "2.00"},
                        "rejected": False,
                    },
                    {"case": 3, "kind": "sweep", "outputs": {}, "rejected": True},
                    {
                        "case": 4,
                        "kind": "sweep",
                        "outputs": {"charge": "0.00"},
                        "rejected": False,
                    },
                    {
                        "case": 5,
                        "kind": "sweep",
                        "outputs": {"charge": "0.00"},
                        "rejected": False,
                    },
                ],
            },
        ]
    }
    spool = (
        "JESMSGLG CHARGE: 9999999\n"
        "@@CASE 001\nCHARGE: 000010{\n"
        " @@CASE 002\nCHARGE: 000030{\n"
        "@@CASE 003\nERR: no\n"
        "@@CASE 004\nCEE3204S The system detected a protection exception\n"
    )
    (tmp_path / "LONGNAM9.txt").write_text(spool)
    scores = m.compare(data, tmp_path)
    got = {r["case"]: r["result"] for r in scores["rows"]}
    assert got == {1: "same", 2: "differs", 3: "same", 4: "abended", 5: "missing"}
    assert scores["findings_same"] == scores["findings"] == 1
    assert "differ" in m.report(scores)


def test_member_names():
    assert m.member("LATEFEE1") == "LATEFEE1"
    assert m.member("KYCSCHED1") == "KYCSCHE1"


def test_job_steps():
    p = {
        "member": "P1",
        "callees": ["K1"],
        "cases": [{"case": 1, "records": ["0001", "Y"]}],
    }
    jcl = m.job(p)
    assert "//COBOL.SYSIN DD DSN=&SYSUID..CBL(K1),DISP=SHR" in jcl
    assert jcl.index("CBL(K1)") < jcl.index("CBL(P1)")
    assert "@@CASE 001\n" in jcl
    assert "//SYSIN DD DATA,DLM=$$\n0001\nY\n$$\n" in jcl
    assert all(len(line) <= 72 for line in jcl.splitlines())
    p["cases"] = [{"case": i, "records": []} for i in range(1, 130)]
    with pytest.raises(ValueError):
        m.job(p)
