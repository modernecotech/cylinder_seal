// Each worker receives source inputs and a policy interval, never projected scores.
self.onmessage = async ({data:{files,grid,range,study,decision}}) => {
    try {
        const read=async name=>Uint8Array.from(atob(files[name]),c=>c.charCodeAt(0))
        const solver=await loadSolver(read)
        if(decision){
            solver.open(grid)
            self.postMessage({decisions:solver.decide(decision.id,decision.study)})
            return
        }
        if(study){
            const count=solver.countCases(study)
            if(!Number.isSafeInteger(count))throw Error("Use the desktop for 64-bit case indices.")
            for(let i=0;i<count;i++){
                let row
                try{row=solver.evaluateCase(study,i)}
                catch(err){row={case:i,error:err.message}}
                self.postMessage({row,count})
            }
            return
        }
        const {stresses}=solver.open(grid)
        for(let stress=0;stress<stresses;stress++){
            const {completed,policies}=solver.block(stress,range)
            self.postMessage({completed,policies})
        }
    } catch(error) {self.postMessage({error:error.message})}
}
