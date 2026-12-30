global.window={}; const fs=require('fs'); const rows=JSON.parse(fs.readFileSync(process.env.DATA||'../churn_playground90.json','utf8')).rows;
const calcs={}; const P=JSON.parse(process.argv[2]||'{}'); global.dash={calc:(id,o)=>{calcs[id]=o.fn}, params:()=>Object.assign({share:10,cmp:'platform',view:'missed',fdim:'',fval:''},P)};
eval(fs.readFileSync('calcs90.js','utf8'));
for (const id of Object.keys(calcs)) { if (id==='explorer') { console.log(id, calcs[id](rows).length, JSON.stringify(calcs[id](rows)[0])); continue; } console.log(id, JSON.stringify(calcs[id](rows))); }
