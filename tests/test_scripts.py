import pytest

from shortsfactory.scripts import parse_scripts


def test_parse_scripts_with_titles_and_untitled_block():
    scripts = parse_scripts(
        "# First title\nFirst line.\nSecond line.\n---\nThird line."
    )

    assert scripts[0].title == "First title"
    assert scripts[0].phrases == ("First line.", "Second line.")
    assert scripts[1].title == ""
    assert scripts[1].phrases == ("Third line.",)


def test_parse_scripts_ignores_empty_blocks_and_blank_lines():
    scripts = parse_scripts("\n---\n# Title\n\nOne line.\n---\n")

    assert len(scripts) == 1
    assert scripts[0].phrases == ("One line.",)


def test_parse_scripts_rejects_title_without_phrases():
    with pytest.raises(ValueError, match="almeno una frase"):
        parse_scripts("# Missing phrases")


def test_parse_scripts_rejects_empty_file():
    with pytest.raises(ValueError, match="nessun copione"):
        parse_scripts(" \n---\n")
