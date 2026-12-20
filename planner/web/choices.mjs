// Keep the form's fields as the single source of values. Short choices are
// visible together. Search large catalogues by name without 139 tiny tabs.
function setupChoices(){
    const pick=document.createElement('dialog')
    pick.className='catalogue'
    pick.setAttribute('aria-labelledby','catalogue-title')
    pick.innerHTML='<div class="bar"><h2 id="catalogue-title"></h2><button type="button" class="secondary" id="catalogue-close">Close</button></div><input type="search" id="catalogue-search" aria-label="Filter choices" placeholder="Search by name"><div id="catalogue-list"></div><p id="catalogue-empty" hidden>No matches. Try a shorter name.</p>'
    document.body.append(pick)
    const search=el('catalogue-search'),list=el('catalogue-list')
    const controls=new WeakMap()
    const nameOf=field=>field.getAttribute('aria-label')||field.labels?.[0]?.firstChild?.textContent.trim()||'Choose an option'
    const phrase=option=>option.textContent.replaceAll('_',' ')
    const button=(value,label)=>{
        const b=document.createElement('button')
        b.type='button'
        b.value=value
        b.textContent=label
        return b
    }
    function commit(field,index){
        if(field.disabled||!field.options[index]||field.options[index].disabled)return
        field.selectedIndex=index
        field.dispatchEvent(new Event('input',{bubbles:true}))
        field.dispatchEvent(new Event('change',{bubbles:true}))
        sync()
    }
    function open(field){
        el('catalogue-title').textContent=nameOf(field)
        list.replaceChildren(...Array.from(field.options,(o,i)=>{
            const b=button(o.value,phrase(o))
            b.disabled=o.disabled
            b.dataset.index=i
            b.setAttribute('aria-pressed',String(o.selected))
            b.onclick=()=>{pick.close();commit(field,i)}
            return b
        }))
        search.value=''
        filter()
        pick.showModal()
        list.scrollTop=0
        search.focus()
    }
    function filter(){
        const terms=search.value.toLowerCase().trim().split(/[\s_]+/)
        let count=0
        for(const b of list.children){
            b.hidden=!terms.every(q=>b.textContent.toLowerCase().includes(q))
            if(!b.hidden)count++
        }
        el('catalogue-empty').hidden=count!==0
    }
    search.oninput=filter
    search.onkeydown=e=>{
        if(e.key==='Enter'){
            e.preventDefault()
            list.querySelector('button:not([hidden]):enabled')?.click()
        }
    }
    el('catalogue-close').onclick=()=>pick.close()
    function update(field){
        let state=controls.get(field)
        if(!state){
            const group=document.createElement('span')
            group.className='choices'
            group.setAttribute('role','group')
            group.setAttribute('aria-label',nameOf(field))
            field.hidden=true
            field.after(group)
            state={group}
            controls.set(field,state)
        }
        const {group}=state
        const size=field.options.length
        group.hidden=!size
        if(!size){group.replaceChildren();state.version=null;return}
        const small=size<=5
        const version=small?JSON.stringify(Array.from(field.options,o=>[o.value,o.textContent,o.disabled])):'index'
        if(version!==state.version){
            group.classList.toggle('indexed',!small)
            state.version=version
            if(small){
                group.replaceChildren(...Array.from(field.options,(o,i)=>{
                    const b=button(o.value,phrase(o))
                    b.onclick=()=>commit(field,i)
                    return b
                }))
            }else{
                const prev=button('prev','‹'),chooser=button('find',''),next=button('next','›')
                prev.setAttribute('aria-label','Previous · '+nameOf(field))
                next.setAttribute('aria-label','Next · '+nameOf(field))
                prev.onclick=()=>commit(field,field.selectedIndex-1)
                next.onclick=()=>commit(field,field.selectedIndex+1)
                chooser.onclick=()=>open(field)
                group.replaceChildren(prev,chooser,next)
            }
        }
        if(small){
            Array.from(group.children).forEach((b,i)=>{
                b.disabled=field.disabled||field.options[i].disabled
                b.setAttribute('aria-pressed',String(i===field.selectedIndex))
            })
        }else{
            const [prev,choose,next]=group.children
            prev.disabled=field.disabled||field.selectedIndex<=0
            next.disabled=field.disabled||field.selectedIndex>=size-1
            choose.disabled=field.disabled
            const label=field.selectedOptions[0]?phrase(field.selectedOptions[0]):'Find'
            choose.textContent=label
            choose.setAttribute('aria-label',label+' · Search '+size+' choices')
            choose.title='Search '+size+' choices'
        }
    }
    function sync(){document.querySelectorAll('select').forEach(update)}
    // Inputs and choices can also be changed by a map, a preset or a replay.
    new MutationObserver(changes=>{
        for(const c of changes){
            if(c.target.tagName==='SELECT'||Array.from(c.addedNodes).some(n=>n.nodeType===1&&(n.matches('select')||n.querySelector('select')))){
                sync()
                break
            }
        }
    }).observe(el('frame'),{childList:true,subtree:true})
    document.addEventListener('change',sync)
    document.addEventListener('click',()=>queueMicrotask(sync))
    sync()
    return {sync}
}
