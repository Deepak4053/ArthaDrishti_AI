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
  assert 'largest fall' in p.inner_text('#answer')
  p.click('#connect')
  p.fill('dialog input','bad')
  p.click('#login button')
  p.wait_for_function("document.querySelector('#status').textContent.includes('token')",timeout=3000)
  p.click('nav button')
  print(w,p.evaluate('document.body.scrollWidth'),errors)
  assert p.evaluate('document.body.scrollWidth')<=w and not errors
  p.get_by_text('Reports',exact=True).click()
  import sys, pathlib
  sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
  from test_reports import document
  p.set_input_files('#pdf',{'name':'sample.pdf','mimeType':'application/pdf','buffer':document()})
  p.wait_for_function("document.querySelector('#reader').textContent.includes('with text')")
  p.fill('#docQ','What was revenue?')
  p.click('#docForm button')
  assert 'Revenue grew' in p.inner_text('#evidence')
  p.click('#forget')
  assert not p.inner_text('#evidence')
  p.click('nav button')
  p.click('summary')
  p.set_input_files('#csv',{'name':'prices.csv','mimeType':'text/csv','buffer':b'date,ticker,close\n2025-04-01,ITC,100\n2025-04-02,ITC,102'})
  p.wait_for_function("document.querySelector('#mode').textContent.includes('Imported')")
  assert '+2.00%' in p.inner_text('#session')
  assert not errors
