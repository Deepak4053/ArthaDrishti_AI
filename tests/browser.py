from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 b=pw.chromium.launch(args=['--no-sandbox'])
 for w in [390,1440]:
  p=b.new_page(viewport={'width':w,'height':900})
  errors=[]
  p.on('pageerror',lambda err:errors.append(err))
  p.goto('http://127.0.0.1:8040/')
  p.locator('#watch button').nth(1).click(timeout=3000)
  p.select_option('#period','1mo')
  assert 'TCS' in p.inner_text('#symbol')
  p.get_by_text('Compare',exact=True).click()
  assert p.locator('progress').count()==5
  p.get_by_text('News',exact=True).click()
  assert 'Connect' in p.inner_text('#brief')
  p.get_by_text('Copilot',exact=True).click()
  p.fill('#question','What is a stock?')
  p.click('#ask button')
  assert 'Connect' in p.inner_text('#answer')
  p.click('#connect')
  p.fill('dialog input','bad')
  p.click('#login button')
  p.wait_for_function("document.querySelector('#status').textContent.includes('token')",timeout=3000)
  p.click('nav button')
  print(w,p.evaluate('document.body.scrollWidth'),errors)
  assert p.evaluate('document.body.scrollWidth')<=w and not errors
