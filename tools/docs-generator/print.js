
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
(async()=>{const jobs=JSON.parse(fs.readFileSync(process.argv[2]));const b=await chromium.launch();
for(const j of jobs){const p=await b.newPage();await p.goto('file://'+path.resolve(j.html),{waitUntil:'networkidle'});
await p.pdf({path:j.pdf,format:'A4',printBackground:true,displayHeaderFooter:true,headerTemplate:'<div></div>',footerTemplate:j.foot,
margin:{top:'14mm',bottom:'16mm',left:'13mm',right:'13mm'}});await p.close();}
await b.close();})();