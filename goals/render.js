// node render.js <worker> <workers> [frame,frame,...]
const {chromium}=require('playwright'),fs=require('fs');const S=process.env.WORK||'/tmp/claude-0/s/614036145784/scratchpad/';
(async()=>{const [w,n,list]=process.argv.slice(2);const TL=JSON.parse(fs.readFileSync(S+'b/tl.json'));
const fr=list?list.split(',').map(Number):[...Array(TL.TOTAL).keys()];
const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto('file://'+S+'overlay.html');await p.evaluate(t=>{TL=t},TL);await p.evaluate(async()=>{for(const x of ['400 40px A','600 40px B','800 40px B','italic 800 40px B'])await document.fonts.load(x)});
for(let i=+w;i<fr.length;i+=+n){await p.evaluate(f=>draw(f),fr[i]);await p.screenshot({path:S+`b/ov/${String(fr[i]).padStart(4,'0')}.png`,omitBackground:true})}
await b.close()})()
