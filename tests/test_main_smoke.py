import pytest

import main


def test_missing_pdf_gives_clear_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="No wage-order PDF"):
        main.find_wage_pdf(tmp_path)


def test_pdf_is_found(tmp_path):
    (tmp_path / "Summary-test.pdf").write_bytes(b"x")
    assert main.find_wage_pdf(tmp_path).name == "Summary-test.pdf"