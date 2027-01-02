"""Reproduce Spot 0.1 comparison limits offline. A changed result requires review."""
from pathlib import Path
from playwright.sync_api import sync_playwright

PROBE = """() => {
    function frame(color, x, size) {
        const c = surface(160, 160), ctx = c.getContext('2d')
        ctx.fillStyle = 'black'
        ctx.fillRect(0, 0, 160, 160)
        ctx.fillStyle = color
        ctx.fillRect(x, x, size, size)
        return c
    }
    $('slider').value = 72
    base = frame('black', 0, 0)
    refs = [base]
    function run(color, x, size) {
        target = frame(color, x, size)
        compare()
        return $('result').textContent
    }
    const results = [run('black', 0, 0), run('white', 40, 2),
                     run('white', 43, 2), run('white', 43, 4),
                     run('#ff0000', 40, 8)]
    refs = [frame('#00ff00', 40, 8)]
    base = refs[0]
    results.push(run('#00ffff', 40, 8))
    refs.push(frame('#0000ff', 40, 8))
    results.push(run('#00ffff', 40, 8))
    return results
}"""

if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/usr/bin/chromium')
        page = browser.new_page(offline=True)
        page.set_content(Path(__file__).with_name('index.html').read_text(encoding='utf8'))
        observed = page.evaluate(PROBE)
        print(browser.version, observed)
        browser.close()
    none = '変化を検出しませんでした'
    one = '要確認　1 区画に変化'
    four = '要確認　4 区画に変化'
    if observed != [none, one, none, one, four, four, none]:
        raise SystemExit('Spot 0.1との差分あり。改善・悪化を確認して記録を更新してください。')
