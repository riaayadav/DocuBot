import React,{useState,useRef,useEffect} from 'react'
import {createRoot} from 'react-dom/client'
import {UploadCloud,FileText,Plus,ArrowUp,ArrowUpRight,BookOpen,Trash2,Menu,ShieldCheck,Clock,ChevronRight} from 'lucide-react'
import './style.css'

async function api(path,options){
  const response=await fetch('/api/'+path,options)
  const data=await response.json()
  if(!response.ok) throw Error(typeof data.detail==='string'?data.detail:'Request failed')
  return data
}
const prompts=['How many vacation days are provided?','What is the equipment allowance?','When are team meetings held?']
function Mark(){return <span className="mark"><BookOpen size={22}/></span>}
function Answer({q,a}){
  return <article><div className="question">{q}</div><div className="row"><Mark/><strong>DocuBot</strong></div>
    {!a?<p>Searching your documents…</p>:<>
      <p>{a.chunks[0]?.file==='Team guide.pdf' ? a.answer.replace(/^Team guide \/ \d+ /,'') : a.answer}</p>
      {a.citations.map(n=>{
        const h=a.chunks[n-1]
        return <details key={n}><summary className="cite"><FileText size={15}/> {h.file} · p. {h.page}</summary><blockquote>{h.text}</blockquote></details>
      })}
      <details><summary><ChevronRight size={15}/> Passages checked ({a.chunks.length})</summary>
        {a.chunks.map((h,i)=><blockquote key={i}><b>{h.file} · p. {h.page} · score {h.score}</b><p>{h.text}</p></blockquote>)}
      </details>
      <small><Clock size={13}/> {a.latency_ms} ms · {a.estimated_usd ? `Estimated ${a.estimated_usd.toFixed(8)}` : 'No API charge'}</small>
    </>}
  </article>
}
function App(){
  const [mode,setMode]=useState('Connecting…'),[lib,setLib]=useState(null),[history,setHistory]=useState([])
  const [query,setQuery]=useState(''),[busy,setBusy]=useState(''),[error,setError]=useState(''),[open,setOpen]=useState(false)
  const input=useRef(),end=useRef()
  useEffect(()=>{api('status').then(d=>setMode(d.mode)).catch(()=>setError('Server unavailable'))},[])
  useEffect(()=>{end.current.scrollIntoView()},[history,busy])
  async function reset(){
    if(lib) await api('documents',{method:'DELETE',headers:{'X-Collection':lib.id}})
    setLib(null);setHistory([]);setError('');setQuery('')
  }
  async function upload(files){
    if(busy||!files.length)return
    setBusy('Indexing PDFs…');setError('');setOpen(false)
    try{
      const form=new FormData()
      for(const f of files) form.append('files',f)
      const d=await api('documents',{method:'POST',body:form})
      await reset()
      setLib({...d,names:files.map(f=>f.name)})
    }catch(e){setError(e.message)}finally{setBusy('')}
  }
  async function ask(q){
    if(!q.trim()||busy||!lib)return
    setQuery('');setError('');setHistory([...history,{q}]);setBusy('Searching…')
    try{
      const a=await api('ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:lib.id,question:q})})
      setHistory([...history,{q,a}])
    }catch(e){setError(e.message);setQuery(q);setHistory(history)}finally{setBusy('')}
  }
  return <div className="app">
    <aside className={open?'open':''}>
      <div className="brand"><Mark/>DocuBot<button className="mobile" onClick={()=>setOpen(false)}>×</button></div>
      <button className="primary" disabled={!!busy} onClick={()=>{setHistory([]);setError('');setQuery('');setOpen(false)}}><Plus size={19}/>New chat</button>
      <h4>Documents <span>{lib?.names.length||0}</span></h4>
      <input type="file" hidden multiple accept=".pdf" ref={input} onChange={e=>{upload([...e.target.files]);e.target.value=''}}/>
      <button disabled={!!busy} className="drop" onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();upload([...e.dataTransfer.files])}} onClick={()=>input.current.click()}>
        <FileText size={19}/>{lib?'Replace PDFs':'Add documents'}<small>Drop up to 8 PDFs here · 25 MB</small></button>
      {lib&&<section>{lib.names.map(n=><div className="file" key={n}><FileText size={18}/>{n}</div>)}
        <small>{lib.pages} text pages · {lib.chunks} chunks</small>
        <button disabled={!!busy} onClick={()=>reset().catch(e=>setError(e.message))}><Trash2 size={15}/>Clear documents</button></section>}
      <footer><ShieldCheck size={19}/><div>Temporary workspace<small>Files expire after one hour</small></div></footer>
    </aside>
    <main>
      <header><button className="mobile" onClick={()=>setOpen(true)}><Menu/></button>Reading room <span className="badge"><i/>{mode}</span></header>
      <div className="scroll"><div className="content">
        {!history.length?<div className="hero">
          <StillLife/>
          <h1>{lib?'What would you like to know?':'What are we reading?'}</h1>
          <p>{lib?'Ask a specific question to find the supporting pages.':'Bring a PDF and a question. I’ll show you the passage where I found the answer.'}</p>
          {!lib?<><button disabled={!!busy} className="primary" onClick={()=>input.current.click()}><UploadCloud size={18}/>Choose a PDF</button>
          <button disabled={!!busy} onClick={async()=>{try{const r=await fetch('/api/sample');await upload([new File([await r.blob()],'Team guide.pdf')])}catch(e){setError(e.message)}}}>Try the team guide <ArrowUpRight size={16}/></button></>:
          lib.names[0]==='Team guide.pdf'&&prompts.map(q=><button className="prompt" key={q} onClick={()=>ask(q)}>{q}<ArrowUpRight size={16}/></button>)}
        </div>:history.map((m,i)=><Answer key={i} {...m}/>)}
        <div ref={end}/></div></div>
      <div className="bottom">
        {error&&<p role="alert">{error}</p>}
        {busy&&<small role="status">{busy}</small>}
        <form onSubmit={e=>{e.preventDefault();ask(query)}}>
          <button type="button" aria-label="Upload PDFs" disabled={!!busy} onClick={()=>input.current.click()}><Plus/></button>
          <input aria-label="Question" disabled={!lib||!!busy} maxLength={1500} value={query} onChange={e=>setQuery(e.target.value)} placeholder={lib?'Ask about your documents…':'Ask about your PDF…'}/>
          <button className="primary" aria-label="Send" disabled={!query.trim()||!!busy}><ArrowUp/></button>
        </form>
        <small>{mode==='OpenAI'?'Document text and questions are sent to OpenAI. Verify citations.':'For the best match, use words from your document.'}</small>
      </div>
    </main>
  </div>
}
createRoot(document.getElementById('root')).render(<App/>)
function StillLife(){
  return <svg className="sketch" viewBox="0 0 300 154" aria-hidden="true" fill="none" stroke="#243d34" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <ellipse cx="149" cy="135" rx="132" ry="6" fill="#e6e5d8" stroke="none"/>
    <path d="M14 134h270M36 129h18m193 0h18"/>
    <g transform="rotate(-3 103 119)">
      <path d="M184 108H51q-16 0-16 13t16 13h133z" fill="#31705a"/>
      <path d="M185 112H62q-10 8 0 17h123q-5-9 0-17Z" fill="#fff9e9"/>
      <path d="M69 117h96m-30 7h44m-136-10v14m5-15v16" strokeWidth="1"/>
    </g>
    <path d="M48 83h105q15 0 15 13t-13 12H48Z" fill="#df8152"/>
    <path d="M48 87h96q7 8 0 17H48q5-8 0-17Z" fill="#fffaf0"/>
    <path d="M55 92h75m-66 6h56m36-10v15" strokeWidth="1"/>
    <path d="M88 95h12v21l-6-5-6 5Z" fill="#dfa939"/>
    <g transform="rotate(6 115 73)">
      <path d="M180 60H70q-13 0-13 11t13 11h110Z" fill="#e7bf69"/>
      <path d="M180 64H83q-7 7 0 14h97q-4-7 0-14Z" fill="#fffaf1"/>
      <path d="M90 69h76m-50 5h49M68 64v14" strokeWidth="1"/>
    </g>
    <path d="M196 94q38-17 36 6-1 18-33 17" strokeWidth="9"/>
    <path d="M196 94q38-17 36 6-1 18-33 17" stroke="#fff7de" strokeWidth="5"/>
    <path d="M158 85q2 45 16 48h23q13-2 14-48Z" fill="#fff7de"/>
    <ellipse cx="184.5" cy="85" rx="26.5" ry="6" fill="#77513b"/>
    <path d="M179 73c-17-19 16-21 1-42m12 40c-10-11 11-14 4-27" stroke="#849584"/>
    <path d="M174 103l2 13m5-13 1 14m5-14v14m6-14-1 13" stroke="#d87b4d" strokeWidth="3"/>
    <path d="M117 44q-1-12-12-14 11-2 12-15 2 12 12 15-11 2-12 14Z" fill="#e7bf69"/>
    <path d="M88 44l-7-7m14 1-2-9m136 39 9-8m-4 16 12-2"/>
  </svg>
}
