"""Real Chromium, authored inputs only; never actual reviewers/labels/corpus.

Run only in the dedicated CI job, not as a local/manual-corpus test. The already
sealed UI bytes are exercised in place; no packet regeneration or model calls.
"""
import json
import os
from pathlib import Path

import pytest

from tools import new_human_v6 as human

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def ui(tmp_path):
    if os.environ.get('SPANVER_ANNOTATION_UI_BROWSER_TEST') != '1':
        pytest.skip('real browser fixtures run in the dedicated CI job')
    # A missing dependency/browser is a failure, not a silently skipped CI test.
    from playwright.sync_api import sync_playwright
    chrome = Path(os.environ['SPANVER_UI_CHROME'])
    assert chrome.is_file()
    items = [
        {'annotation_id': 'authored-only-one', 'document_text': '🦔 Завод выпустил 12 деталей. <b>Это текст, не HTML.</b>',
         'model_output': '🦔 Завод выпустил 42 детали. Ёж прочитал отчёт.', 'question_text': ''},
        {'annotation_id': 'authored-only-two', 'document_text': 'Документ: поставки завершены.\nВторая строка.',
         'model_output': 'Поставки завершены.\nВторая строка.', 'question_text': 'Что завершено?'}]
    for item in items:
        item['input_sha256'] = human.input_sha(item)
    source = tmp_path / 'items.jsonl'
    human.write_jsonl(source, items)
    with sync_playwright() as runner:
        browser = runner.chromium.launch(executable_path=str(chrome), headless=True,
                                         args=['--no-sandbox', '--disable-dev-shm-usage'])
        context = browser.new_context(accept_downloads=True)
        requests = []
        def denied(route):
            requests.append(route.request.url)
            route.abort()
        context.route('http://**/*', denied)
        context.route('https://**/*', denied)
        page = context.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto((ROOT / 'tools/templates/new-gold-annotator.html').as_uri())
        yield page, source, items, tmp_path
        assert not requests, 'offline tool attempted a network request'
        assert not errors, 'uncaught browser errors: ' + repr(errors)
        context.close()
        browser.close()


def load(ui):
    page, source, _, _ = ui
    page.set_input_files('#itemsFile', str(source))
    page.wait_for_function("document.getElementById('position').textContent === '1 / 2'")
    return page


def select(page, word):
    page.eval_on_selector('#answer', "(a,word)=>{const i=a.value.indexOf(word); if(i<0)throw Error('fixture selection missing'); a.setSelectionRange(i,i+word.length)}", word)
    page.click('#add')


def download(ui, *, accept_incomplete=False):
    page, _, _, folder = ui
    if accept_incomplete:
        page.once('dialog', lambda dialog: dialog.accept())
    with page.expect_download() as pending:
        page.click('#download')
    result = pending.value
    assert result.suggested_filename == 'annotations.jsonl'
    target = folder / 'authored-browser-export.jsonl'
    result.save_as(target)
    return target, human.jsonl(target)


def test_unicode_span_clean_download_strict_import_and_resume(ui):
    page = load(ui)
    assert page.locator('#document b').count() == 0
    assert page.locator('#document').inner_text() == ui[2][0]['document_text']
    assert page.locator('#answer').get_attribute('readonly') is not None
    select(page, '42')
    page.fill('#reason', 'Авторский тест интерфейса: число отличается от документа')
    page.click('#complete')
    assert 'Завершено 1/2' in page.locator('#status').inner_text()
    page.click('#next')
    page.check('#clean')
    page.fill('#reason', 'Авторский тест интерфейса: ответ дословно поддержан')
    page.click('#complete')
    path, rows = download(ui)
    by_id = {p['annotation_id']: p for p in ui[2]}
    valid = human.validate_rows(rows, by_id, complete_required=True)
    first, second = (valid[p['annotation_id']] for p in ui[2])
    pos = ui[2][0]['model_output'].index('42')
    assert first['spans'] == [{'start': pos, 'end': pos+1, 'text': '42', 'type': 'number'}]
    assert second['spans'] == []
    # Reload has no persisted input or annotation state; resume is explicit.
    page.reload()
    assert page.locator('#position').inner_text() == 'Пакет не загружен'
    load(ui)
    page.set_input_files('#passFile', str(path))
    page.wait_for_function("document.getElementById('status').textContent.includes('Завершено 2/2')")
    _, resumed = download(ui)
    assert rows == resumed


def test_rejects_overlap_half_surrogate_and_empty_completion(ui):
    page = load(ui)
    page.fill('#reason', 'Авторская проверка запрета пустой метки')
    page.click('#complete')
    assert 'spans' in page.locator('#message').inner_text()
    select(page, '42')
    select(page, '42')
    assert 'пересекаться' in page.locator('#message').inner_text()
    assert page.locator('#spans p').count() == 1
    # UTF-16 selection may cut a supplementary code point; it must fail closed.
    page.eval_on_selector('#answer', '(a)=>a.setSelectionRange(0,1)')
    page.click('#add')
    assert 'Unicode' in page.locator('#message').inner_text()
    assert page.locator('#spans p').count() == 1
    # Unsaved draft is not silently committed when moving to another input.
    page.click('#next')
    page.click('#prev')
    assert page.locator('#spans p').count() == 0
    assert 'pending' in page.locator('#status').inner_text()


def test_pending_and_uncertain_export_are_never_clean_or_final_gold(ui):
    page = load(ui)
    page.fill('#reason', 'Авторская проверка unresolved задания, не human разметка')
    page.click('#uncertain')
    _, rows = download(ui, accept_incomplete=True)
    assert [r['status'] for r in rows] == ['uncertain', 'pending']
    assert all(r['spans'] is None for r in rows)
    by_id = {p['annotation_id']: p for p in ui[2]}
    assert len(human.validate_rows(rows, by_id)) == 2
    with pytest.raises(ValueError, match='every locked'):
        human.validate_rows(rows, by_id, complete_required=True)


def test_prediction_fields_duplicate_IDs_and_wrong_pass_identity_are_rejected(ui):
    page = load(ui)
    bad = ui[3] / 'invalid-authored-input.jsonl'
    for rows in ([dict(ui[2][0], risk=.9), ui[2][1]], [ui[2][0], ui[2][0]]):
        human.write_jsonl(bad, rows)
        # Different filenames force a native file-input change for both fixtures.
        alias = bad.with_name('invalid-' + str(len(json.dumps(rows))) + '.jsonl')
        alias.write_bytes(bad.read_bytes())
        page.set_input_files('#itemsFile', str(alias))
        page.wait_for_function("document.getElementById('message').textContent.includes('запрещены')")
        assert page.locator('#identity').inner_text() == ui[2][0]['annotation_id']
    forged = [dict(annotation_id=p['annotation_id'], input_sha256=p['input_sha256'], status='pending',
                   spans=None, rationale='', evidence=[]) for p in ui[2]]
    forged[0]['input_sha256'] = '0'*64
    human.write_jsonl(bad, forged)
    page.set_input_files('#passFile', str(bad))
    page.wait_for_function("document.getElementById('message').textContent.includes('SHA')")
    assert 'pending' in page.locator('#status').inner_text()
