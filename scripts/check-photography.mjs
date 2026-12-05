import assert from 'node:assert/strict';
import {existsSync} from 'node:fs';
import {gallery} from '../app/lib/gallery.ts';
import {heroes,sections} from '../app/lib/photography.ts';
import {entries} from '../app/lib/site-content.ts';
assert.equal(gallery.length,79);
const keys=gallery.map(p=>p.src.split('/').pop().split('.')[0]);
assert.equal(new Set(keys).size,79);
for(const p of gallery){assert.ok(existsSync('public'+p.src),p.src);assert.ok(p.alt&&p.category);}
assert.ok(!keys.includes('farm-1QSnGS40SS9TEbeHDCH4bMuHwGg9uUCY3'));
const assigned=[...Object.values(heroes),...Object.values(sections).flatMap(Object.values)];
assert.equal(new Set(assigned).size,assigned.length,'Duplicate editorial photograph');
for(const key of assigned)assert.ok(keys.includes(key),key);
for(const path of Object.keys(heroes))assert.ok(entries.some(e=>e[0]===path),path);
for(const [path,items] of Object.entries(sections)){const entry=entries.find(e=>e[0]===path);assert.ok(entry,path);for(const i of Object.keys(items))assert.ok(Number(i)<entry[4].length,path);}
assert.ok(!heroes.gallery);
console.log('PASS: 79 assets; '+assigned.length+' unique editorial placements');
