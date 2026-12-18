// Each worker receives source inputs and a policy interval, never projected scores.
self.onmessage = async ({data:{files,grid,range}}) => {
    try {
        const read=async name=>Uint8Array.from(atob(files[name]),c=>c.charCodeAt(0))
        const solver=await loadSolver(read)
        const {stresses}=solver.open(grid)
        for(let stress=0;stress<stresses;stress++){
            const {completed,policies}=solver.block(stress,range)
            self.postMessage({completed,policies})
        }
    } catch(error) {self.postMessage({error:error.message})}
}
