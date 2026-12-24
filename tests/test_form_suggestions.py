"""Opt-in suggestions for JavaScript forms."""

import pytest

from ionbus_flapi import FormComponent, FormElement


def test_suggestion_controls():
    form = FormComponent(
        elements=[
            FormElement(name="ticker", box=True),
            FormElement(name="calls", checkbox=True),
            FormElement(name="contract", values=[]),
            FormElement(name="search", box=True, values=[]),
            FormElement(name="notes", box=True),
        ],
        js_save_function="/save",
        js_suggest_function="/suggest",
        js_suggest_fields=["ticker", "calls"],
    )
    html = form.get_html()
    assert 'value="None"' not in html
    assert 'list="search_listname"' in html
    assert '<datalist id="search_listname">' in html
    js = form.get_document_ready_js()
    assert '"sources": ["ticker", "calls"]' in js
    assert '"targets": ["contract", "search"]' in js
    assert '"url": "/suggest"' in js
    assert "url: '/save'" in js


def test_no_suggestions_by_default():
    form = FormComponent(
        [FormElement(name="ticker", box=True)], js_save_function="/save"
    )
    assert "data-suggest-status" not in form.get_html()
    assert "data-suggest-status" not in form.get_document_ready_js()


@pytest.mark.parametrize(
    "save, sources, error",
    [
        (None, ["ticker"], "js_save_function"),
        ("/save", [], "js_suggest_fields"),
        ("/save", ["missing"], "js_suggest_fields"),
        ("/save", ["contract"], "suggestion target"),
    ],
)
def test_invalid_suggestion_config(save, sources, error):
    with pytest.raises(ValueError, match=error):
        FormComponent(
            [
                FormElement(name="ticker", box=True),
                FormElement(name="contract", values=[]),
            ],
            js_save_function=save,
            js_suggest_function="/suggest",
            js_suggest_fields=sources,
        )


def test_empty_dropdown_keeps_default_without_suggestions():
    element = FormElement(name="ticker", values=[], default="AAPL")
    assert '<option value="AAPL" selected="selected">' in element.stringify()


def test_empty_box_without_suggestions_is_plain_text():
    html = FormElement(name="ticker", box=True, values=[]).stringify()
    assert 'type="text"' in html
    assert "datalist" not in html
    assert "placeholder=" not in html
