'use strict';
// Generic lookup table at all permitted integer lengths. No access to a project file or a sample.
const fs=require('node:fs');
const n=2000001;
const table=Buffer.alloc(8*n);
for(let k=0;k<n;++k) table.writeDoubleLE(Math.log1p(k),k*8);
fs.writeFileSync(1,table);
