/* Inspeção de texto renderizado, gradientes, placeholders e estados de foco.
 * Execute com Node e Playwright disponíveis. Usa fixtures sem acesso ao banco.
 */
const {chromium} = require('playwright');
const {spawn} = require('node:child_process');
const path = require('node:path');
const fs = require('node:fs');
const root = path.resolve(__dirname, '..');
const python = path.join(root, 'venv', 'Scripts', 'python.exe');

function audit() {
  const rgba = s => { const a = (s.match(/[\d.]+/g)||[]).map(Number); return [a[0]||0,a[1]||0,a[2]||0,a.length>3?a[3]:1]; };
  const blend = (a,b) => [0,1,2].map(i=>a[i]*a[3]+b[i]*(1-a[3])).concat(1);
  const luminance = a => a.slice(0,3).map(c=>{c/=255;return c<=.04045?c/12.92:((c+.055)/1.055)**2.4;}).reduce((s,c,i)=>s+c*[.2126,.7152,.0722][i],0);
  const ratio = (a,b) => {const x=luminance(a),y=luminance(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05);};
  function backgrounds(el) {
    const chain=[]; for(let p=el;p;p=p.parentElement) chain.unshift(p);
    let colors=[[255,255,255,1]];
    for(const p of chain) {
      const s=getComputedStyle(p),bg=rgba(s.backgroundColor);
      colors=colors.map(c=>blend(bg,c));
      if(s.backgroundImage.startsWith('linear-gradient')) {
        const stops=s.backgroundImage.match(/rgba?\([^)]+\)/g)||[];
        colors=colors.flatMap(c=>stops.map(stop=>blend(rgba(stop),c)));
      }
    }
    return colors;
  }
  const issues=[],checks=[];
  for(const el of document.querySelectorAll('body *')) {
    if(el.closest('[aria-hidden="true"]') || !el.getClientRects().length || getComputedStyle(el).visibility!=='visible') continue;
    const text=[...el.childNodes].filter(n=>n.nodeType===3).map(n=>n.textContent.trim()).join(' ').trim();
    const placeholder=el.matches('input[placeholder],textarea[placeholder]')&&!el.value?el.getAttribute('placeholder'):'';
    for(const [value,pseudo] of [[text,null],[placeholder,'::placeholder']]) {
      if(!value)continue;
      const s=getComputedStyle(el,pseudo),fg=rgba(s.color),bgs=backgrounds(el);
      const contrast=Math.min(...bgs.map(bg=>ratio(blend(fg,bg),bg)));
      const record={tag:el.tagName, class:el.className, text:value.slice(0,80), ratio:+contrast.toFixed(2),color:s.color};
      checks.push(record); if(contrast<4.5)issues.push(record);
    }
  }
  return {issues,minimum:Math.min(...checks.map(c=>c.ratio)),count:checks.length};
}

(async()=>{
  const server=spawn(python,[path.join(__dirname,'preview_pages.py')],{stdio:['ignore','pipe','pipe']});
  let browser;
  try {
    const port=await new Promise((resolve,reject)=>{
      let out='';const timeout=setTimeout(()=>reject(Error('Preview não iniciou')),15000);
      server.stdout.on('data',chunk=>{out+=chunk;const match=out.match(/PORT=(\d+)/);if(match){clearTimeout(timeout);resolve(match[1]);}});
      server.on('error',reject);server.on('exit',code=>{if(code)reject(Error('Preview encerrou: '+code));});
    });
    browser=await chromium.launch({channel:'msedge',headless:true});
    const page=await browser.newPage({viewport:{width:1366,height:900}});
    await page.route('https://fonts.googleapis.com/**',route=>route.abort());
    await page.route('https://fonts.gstatic.com/**',route=>route.abort());
    const failures=[];let count=0,min=Infinity;
    for(const route of ['','login','cadastro','recuperar-senha','redefinir-senha','painel','produtos','validade','lote/1','baixa/1']) {
      await page.goto(`http://127.0.0.1:${port}/${route}`);
      if(route==='produtos')await page.locator('#product-count').filter({hasText:'1'}).waitFor();
      if(route==='painel')await page.locator('#stat-products').filter({hasText:'1'}).waitFor();
      if(route==='validade')await page.locator('#expired-count').filter({hasText:'1'}).waitFor();
      const variants=['normal'];if(route==='produtos')variants.push('modal','erro');
      for(const variant of variants) {
        if(variant==='modal')await page.locator('#open-form').click();
        if(variant==='erro')await page.evaluate(()=>{const e=document.querySelector('#product-form-error');e.textContent='Este código de barras já pertence a outro produto.';e.classList.remove('hidden');});
        const result=await page.evaluate(audit);count+=result.count;min=Math.min(min,result.minimum);
        for(const issue of result.issues)failures.push({route,variant,...issue});
      }
    }
    await page.goto(`http://127.0.0.1:${port}/`);
    for(const width of [390,680]){
      await page.setViewportSize({width,height:844});
      const metrics=await page.evaluate(()=>({w:innerWidth,scroll:document.documentElement.scrollWidth}));
      if(metrics.scroll>metrics.w)failures.push({route:'/',width,overflow:metrics});
    }
    console.log(JSON.stringify({checkedText:count,minimum:min,failures},null,2));
    if(failures.length)process.exitCode=1;
  } finally {if(browser)await browser.close();server.kill();}
})().catch(error=>{console.error(error.message);process.exitCode=1;});
