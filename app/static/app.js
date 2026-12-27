const $=id=>document.getElementById(id);
async function api(path,method='GET',body){
 const r=await fetch('/api/'+path,{method,headers:{'Content-Type':'application/json'},...(body?{body:JSON.stringify(body)}:{})});
 const data=await r.json();if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Check your input and try again.');return data;
}
function node(tag,text,cls){let n=document.createElement(tag);n.textContent=text;if(cls)n.className=cls;return n;}
function clearAnswer(){$('answer').textContent='Knowledge base changed. Ask a new question to retrieve current sources.';$('sources').replaceChildren();$('sourceBlock').hidden=true;$('modeBadge').textContent='Ready';}
async function load(){
 const [docs,health]=await Promise.all([api('documents'),api('health')]);$('count').textContent=docs.length;$('docs').replaceChildren();$('mode').options[1].disabled=!health.generation_configured;
 if(!health.generation_configured&&$('mode').value==='openai')$('mode').value='local';
 $('consentRow').hidden=$('mode').value!=='openai';
 if(!docs.length)$('docs').append(node('p','No documents yet.','muted small'));
 docs.forEach(d=>{let card=node('div','','doc');card.append(node('b',d.title),node('p',d.chunks+' searchable passage(s)'));let b=node('button','Remove','secondary');b.onclick=async()=>{if(!confirm('Remove this document and its passages?'))return;try{await api('documents/'+d.id,'DELETE');clearAnswer();await load();}catch(e){$('status').textContent=e.message;}};card.append(b);$('docs').append(card);});
 $('sample').disabled=docs.some(d=>d.title==='Demo Store Handbook');
}
$('add').onclick=()=>{$('docForm').reset();$('docError').textContent='';$('docDialog').showModal();};
$('cancel').onclick=()=>$('docDialog').close();
$('file').onchange=async()=>{const file=$('file').files[0];if(!file)return;try{if(file.size>120000)throw Error('Text file is too large.');const content=await file.text();if(content.length>30000||content.includes('\0'))throw Error('Use plain text with at most 30,000 characters.');$('docText').value=content;$('title').value=file.name.slice(0,120);$('docError').textContent='';}catch(e){$('docError').textContent=e.message;}};
$('docForm').onsubmit=async e=>{e.preventDefault();const btn=e.currentTarget.querySelector('button:not([type=button])');btn.disabled=true;$('docError').textContent='';try{await api('documents','POST',{title:$('title').value,text:$('docText').value});$('docDialog').close();clearAnswer();await load();}catch(e){$('docError').textContent=e.message;}finally{btn.disabled=false;}};
$('sample').onclick=async()=>{try{$('sample').disabled=true;await api('documents','POST',{title:'Demo Store Handbook',text:'Returns are accepted within 14 days of delivery with proof of purchase. Products must be unused. Refunds are issued to the original payment method within 7 business days after inspection. Standard shipping takes 3 to 5 business days. Customer support is available Monday to Friday from 9 AM to 5 PM. Wholesale orders require a minimum of 25 units. This is fictional sample information for demonstration.'});clearAnswer();await load();}catch(e){$('status').textContent=e.message;$('sample').disabled=false;}};
$('mode').onchange=()=>{$('consentRow').hidden=$('mode').value!=='openai';$('consent').checked=false;};
$('question').oninput=()=>{$('error').textContent='';};
$('askForm').onsubmit=async e=>{e.preventDefault();$('askBtn').disabled=true;$('error').textContent='';$('answer').textContent='Searching the knowledge base…';$('modeBadge').textContent='Working';$('sources').replaceChildren();$('sourceBlock').hidden=true;
 try{let data=await api('ask','POST',{question:$('question').value,mode:$('mode').value,top_k:Number($('top').value),consent:$('consent').checked});$('answer').textContent=data.answer;$('modeBadge').textContent=data.grounding==='no_match'?'No match':data.mode==='local'?'Retrieved excerpts':'AI-generated · verify';$('sourceBlock').hidden=!data.sources.length;data.sources.forEach(s=>{let card=node('article','','source');card.append(node('b','['+s.citation+'] '+s.title),node('p','Passage '+(s.chunk_index+1)+' · relevance '+s.score),node('p',s.content));$('sources').append(card);});}
 catch(e){$('error').textContent=e.message;$('answer').textContent='Unable to complete this question.';$('modeBadge').textContent='Error';}finally{$('askBtn').disabled=false;}
};
load().catch(e=>$('status').textContent=e.message);
