// Measure unpacked output. WeChat DevTools reports compressed upload sizes separately.
const fs = require('node:fs')
const path = require('node:path')
const crypto = require('node:crypto')
const root = path.resolve(__dirname, '../dist/build/mp-weixin')
const baseline = path.join(__dirname, 'mp-baseline.json')
const files = fs.readdirSync(root, {recursive:true}).filter(f => fs.statSync(path.join(root,f)).isFile()).map(f => f.split(path.sep).join('/'))
const code = files.filter(f => /\.(js|json|wxml|wxss|wxs)$/.test(f)).map(f => fs.readFileSync(path.join(root,f),'utf8')).join(' ')
const groups = {}
const hashes = new Map()
const duplicates = []
const unused = []
let bytes = 0
for (const f of files) {
  const file = path.join(root,f)
  if (/^static\/hand-(porcelain|amber|honey)\.png$/.test(f) && !code.includes('static/hand-') && !code.includes(path.basename(f)) && fs.existsSync(path.resolve(__dirname,'../src',f))) {
    unused.push(f)
    if (process.argv.includes('--trim')) {
      // Only generated copies, never src/static.
      fs.unlinkSync(file)
      continue
    }
  }
  const data = fs.readFileSync(file)
  const group = f.startsWith('static/') ? f.split('/').slice(0,2).join('/') : 'program'
  bytes += data.length
  groups[group] = (groups[group] || 0) + data.length
  if (!f.startsWith('static/')) continue
  const hash = crypto.createHash('sha256').update(data).digest('hex')
  if (hashes.has(hash)) duplicates.push([hashes.get(hash),f])
  hashes.set(hash,f)
}
if (process.argv.includes('--baseline')) fs.writeFileSync(baseline,JSON.stringify({bytes,groups},null,2)+'\n')
const before = JSON.parse(fs.readFileSync(baseline,'utf8'))
console.log({bytes,delta:bytes-before.bytes,groups,duplicates,unused})
