// The same entry point runs in a dedicated browser worker or the headless check.
export async function openSolver(read = fetchLocal) {
    return loadSolver(read)
}
async function fetchLocal(name) {
    const r = await fetch(new URL(name, import.meta.url))
    if (!r.ok) throw Error(name + ' ' + r.status)
    return new Uint8Array(await r.arrayBuffer())
}
export async function loadSolver(read) {
    const encoder = new TextEncoder()
    const decoder = new TextDecoder()
    const binary = await read('solver.wasm')
    const {instance} = await WebAssembly.instantiate(binary, {})
    const wasm = instance.exports
    const call = (op, id = 0, input = new Uint8Array()) => {
        if (!Number.isInteger(id) || id < 0 || id > 0xffffffff) throw Error('Invalid index')
        const ptr = wasm.allocate(input.length)
        new Uint8Array(wasm.memory.buffer, ptr, input.length).set(input)
        const size = wasm.request(op, id)
        const result = JSON.parse(decoder.decode(new Uint8Array(wasm.memory.buffer, wasm.output(), size)))
        if (result?.error) throw Error(result.error)
        return result
    }
    const manifest = await read('data/manifest.json')
    const names = Object.keys(JSON.parse(decoder.decode(manifest)))
    await Promise.all(['manifest.json', ...names].map(async name => {
        if (!/^[a-z_]+\.(json|geojson|geoparquet|parquet)$/.test(name)) throw Error('Invalid catalogue filename')
        const key = encoder.encode(name)
        const bytes = name === 'manifest.json' ? manifest : await read('data/' + name)
        const packed = new Uint8Array(key.length + bytes.length)
        packed.set(key)
        packed.set(bytes, key.length)
        call(0, key.length, packed)
    }))
    return {
        open: grid => call(1, 0, grid ? encoder.encode(JSON.stringify(grid)) : undefined),
        decide: (id,study) => call(11,id,encoder.encode(JSON.stringify(study))),
        replay: id => call(2,id), shock: index => call(3,index),
        block: (index,range) => call(4,index,range ? encoder.encode(JSON.stringify(range)) : undefined),
        frontier: policies => call(7,0,encoder.encode(JSON.stringify(policies))),
        countCases: study => call(8,0,encoder.encode(JSON.stringify({study,index:0}))),
        evaluateCase: (study,index) => call(9,0,encoder.encode(JSON.stringify({study,index}))),
        selectCase: (study,index) => call(10,0,encoder.encode(JSON.stringify({study,index}))),
        verify: () => call(5), score: id => call(6,id)
    }
}
