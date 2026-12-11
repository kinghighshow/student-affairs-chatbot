const test = require('node:test');
const assert = require('node:assert/strict');
const { safeUrl, normaliseResponse } = require('../../static/js/chat-core.js');
const advisor = 'https://studentsuccess.conestogac.on.ca/';
test('official HTTPS source is allowed',()=>assert.equal(safeUrl(advisor),advisor));
test('college mailbox is allowed',()=>assert.equal(safeUrl('mailto:StudentFees@conestogac.on.ca'),'mailto:StudentFees@conestogac.on.ca'));
for(const url of ['javascript:alert(1)','data:text/html,hello','http://conestogac.on.ca/','https://conestogac.on.ca.evil.example/','https://evilconestogac.on.ca/','//conestogac.on.ca/','mailto:test@evil.example','mailto:test@conestogac.on.ca?body=secret','not a url',null]){
 test(`reject unsafe or invalid source: ${url}`,()=>assert.equal(safeUrl(url),null));
}
test('FAQ reply preserves plain text and source metadata',()=>{const d=normaliseResponse({reply:'<script>literal text</script>',escalate:false,sources:[{title:'FAQ',page:'1',url:advisor}]},advisor);assert.equal(d.reply,'<script>literal text</script>');assert.equal(d.sources.length,1);});
test('escalation overrides answer and drops all FAQ sources',()=>{const d=normaliseResponse({reply:'unsafe FAQ',escalate:true,sources:[{title:'FAQ'}],advisor_url:'javascript:alert(1)'},advisor);assert.notEqual(d.reply,'unsafe FAQ');assert.deepEqual(d.sources,[]);assert.equal(d.advisorUrl,advisor);});
for(const value of [{reply:'ok'},{reply:'ok',escalate:'false'},{reply:' ',escalate:false},{reply:'ok',escalate:false,sources:{}},null]){
 test(`reject malformed payload ${JSON.stringify(value)}`,()=>assert.throws(()=>normaliseResponse(value,advisor),/invalid-response/));
}
test('escalation can omit an ordinary answer',()=>assert.equal(normaliseResponse({escalate:true},advisor).escalate,true));
test('invalid source entries are ignored',()=>assert.deepEqual(normaliseResponse({reply:'ok',escalate:false,sources:[null,{},42]},advisor).sources,[]));

test('FAQ government sources are allowed with exact host matching',()=>{
 for(const url of ['https://www.ontario.ca/page/how-apply-osap','https://www.csnpe-nslsc.canada.ca/en/home']) assert.equal(safeUrl(url),url);
 for(const url of ['https://www.ontario.ca.evil.example/','https://evil.ontario.ca/','http://www.ontario.ca/']) assert.equal(safeUrl(url),null);
});
