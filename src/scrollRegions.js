const selector='.table-scroll,.fleet-scroll,.history-table-wrap,.settings-tabs,.stock-filter-strip'
const state=new WeakMap()

function tableLabel(region){
 const section=region.closest('section,.vehicle-history,.timesheet-history,.report-table,.recycle-group,.settings-section,.stock-review,.my-day')
 const heading=section?.querySelector('h1,h2,h3')||region.closest('main')?.querySelector('h1')
 const name=heading?.textContent?.replace(/\s+/g,' ').trim()
 return name?name+' table, horizontally scrollable':'Scrollable data table'
}

function regionLabel(region){
 if(region.matches('.settings-tabs'))return 'Settings sections, horizontally scrollable'
 if(region.matches('.stock-filter-strip'))return 'Stock workflow filters, horizontally scrollable'
 return tableLabel(region)
}

function syncRegion(region,resizeObserver){
 let meta=state.get(region)
 if(!meta){
  meta={tabIndex:false,role:false,label:false,scroll:null,observed:false}
  state.set(region,meta)
 }
 if(!meta.observed){
  resizeObserver.observe(region)
  meta.observed=true
 }
 const overflow=region.scrollWidth-region.clientWidth>1
 if(!overflow){
  region.classList.remove('is-scrollable','is-scroll-start','is-scroll-end')
  if(meta.tabIndex)region.removeAttribute('tabindex')
  if(meta.role)region.removeAttribute('role')
  if(meta.label)region.removeAttribute('aria-label')
  meta.tabIndex=meta.role=meta.label=false
  return
 }
 if(!region.hasAttribute('tabindex')){
  region.tabIndex=0
  meta.tabIndex=true
 }
 if(region.tagName!=='NAV'&&!region.hasAttribute('role')){
  region.setAttribute('role','region')
  meta.role=true
 }
 if(!region.hasAttribute('aria-label')&&!region.hasAttribute('aria-labelledby')){
  region.setAttribute('aria-label',regionLabel(region))
  meta.label=true
 }
 const max=region.scrollWidth-region.clientWidth
 region.classList.add('is-scrollable')
 region.classList.toggle('is-scroll-start',region.scrollLeft<=4)
 region.classList.toggle('is-scroll-end',region.scrollLeft>=max-4)
 if(!meta.scroll){
  meta.scroll=()=>{
   const limit=region.scrollWidth-region.clientWidth
     if(limit<=1){
      region.classList.remove('is-scrollable','is-scroll-start','is-scroll-end')
      return
     }
     region.classList.add('is-scrollable')
   region.classList.toggle('is-scroll-start',region.scrollLeft<=4)
   region.classList.toggle('is-scroll-end',region.scrollLeft>=limit-4)
  }
  region.addEventListener('scroll',meta.scroll,{passive:true})
 }
}

export function enhanceScrollRegions(root=document.getElementById('workspace-content')||document.body){
 if(!root)return()=>{}
 const resizeObserver=new ResizeObserver(entries=>{
  for(const entry of entries)syncRegion(entry.target,resizeObserver)
 })
 let frame=0
 const scan=()=>{
  if(frame)return
  frame=requestAnimationFrame(()=>{
   frame=0
   root.querySelectorAll(selector).forEach(region=>syncRegion(region,resizeObserver))
  })
 }
 const mutations=new MutationObserver(scan)
 mutations.observe(root,{childList:true,subtree:true,characterData:true})
 scan()
 return()=>{
  mutations.disconnect()
  resizeObserver.disconnect()
  if(frame)cancelAnimationFrame(frame)
 }
}
