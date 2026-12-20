// Optional full Chrome run. Only the test harness uses Playwright.
// The page receives no desktop results, no script injection and no network.
import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import {createRequire} from 'node:module'
import {join} from 'node:path'
import {pathToFileURL} from 'node:url'

const require=createRequire(new URL('../target/browser-tests/package.json',import.meta.url))
const {chromium}=require('playwright-core')
const directory=process.argv[2]
assert(directory,'Pass the output directory of cylinder-plan search')
const preview=process.argv[3]?pathToFileURL(process.argv[3]):new URL('../target/native-preview.html',import.meta.url)
const browser=await chromium.launch({
    executablePath:process.env.CHROME??'/usr/bin/google-chrome',
    chromiumSandbox:true,
    args:['--disable-background-networking']
})
try{
    const context=await browser.newContext({offline:true,acceptDownloads:true})
    const page=await context.newPage()
    const errors=[]
    page.on('pageerror',e=>errors.push(e.message))
    page.on('request',r=>{
        if(/^https?:/.test(r.url()))errors.push('Unexpected network request '+r.url())
    })
    const download=async id=>{
        const [file]=await Promise.all([
            page.waitForEvent('download'),
            page.locator('#'+id).click()
        ])
        assert.equal(await file.failure(),null)
        return JSON.parse(await readFile(await file.path(),'utf8'))
    }
    await page.goto(preview.href+'#comparison')
    const compare=page.locator('#compare')
    const status=page.locator('#search-note')
    const offers=page.locator('#choices button')
    await compare.click()
    await page.waitForFunction(()=>document.querySelector('#progress').value>0,null,{timeout:120000})
    await compare.click()
    assert.match(await status.innerText(),/cancelled/)
    assert.equal(await offers.count(),0)
    await compare.click()
    await page.waitForFunction(()=>/alternatives|stopped/.test(document.querySelector('#search-note').textContent),null,{timeout:1800000})
    const message=await status.innerText()
    console.log(message)
    assert.match(message,/1,048,576 plans checked/)
    const comparison=await download('save-search')
    assert.equal(comparison.policies.length,8192)
    assert.equal(new Set(comparison.policies.map(p=>p.policy)).size,8192)

    // Read the independent native result after the browser finishes.
    const [, ...rows]=(await readFile(join(directory,'frontier.csv'),'utf8')).trim().split(/\r?\n/)
    const expected=rows.map(r=>r.split(','))
    assert(expected.length>0,'Reference search has no alternatives to open')
    assert.deepEqual(await offers.allTextContents(),expected.map(r=>r[1]))
    assert.deepEqual(comparison.frontier.map(p=>p.policy),expected.map(r=>Number(r[0])))
    const outcomes=new Set(expected.map(r=>JSON.stringify(r.slice(2,8).map(Number))))
    assert.equal(comparison.distinctOutcomes,outcomes.size)
    await offers.first().click()
    const id=Number(expected[0][1])
    assert((await page.locator('#status').innerText()).includes('Plan '+id+' '))
    const replay=await download('download')
    assert.equal(replay.score.id,id)
    assert.equal(replay.monthly.length,288)
    assert.equal(replay.regional_provision.length,288*18)
    assert.deepEqual(replay.grid,comparison.grid)
    await page.locator('#pathways').waitFor()
    await page.locator('#edit-plan').click()
    await page.locator('#price').fill('1.2')
    assert.equal(await offers.count(),0)
    assert(await page.locator('#save-search').isHidden())
    assert(await page.locator('#download').isDisabled())
    assert.deepEqual(errors,[])
    console.log('Offline cancellation, restart, all alternatives, downloads, replay and invalidation passed.')
}finally{
    await browser.close()
}
