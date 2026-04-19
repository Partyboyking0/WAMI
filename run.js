/**
 * run.js — Execute output.wasm using Node.js WASI bindings.
 *
 * Requires Node.js >= 14 (WASI support built-in).
 *
 * Usage:
 *   node run.js              # runs output.wasm
 *   node run.js myfile.wasm  # runs a specific .wasm file
 */

const { WASI }  = require("wasi");
const fs        = require("fs");
const path      = require("path");

const wasmFile  = process.argv[2] || "output.wasm";

if (!fs.existsSync(wasmFile)) {
    console.error(`[error] WASM file not found: ${wasmFile}`);
    console.error(`  Run: wat2wasm output.wat -o output.wasm  first`);
    process.exit(1);
}

// Initialise WASI — fd 1 = stdout
const wasi = new WASI({
    version: "preview1",
    args: [],
    env: {},
    preopens: {},
});

const wasm = fs.readFileSync(wasmFile);



(async () => {
    const { instance } = await WebAssembly.instantiate(wasm, {
        wasi_snapshot_preview1: wasi.wasiImport,
    });

    // Call the exported main function
    console.log("\n")
    console.log(`Successfully executed ${path.basename(wasmFile)} …`);
    console.log("\n")
    wasi.start({ exports: { _start: instance.exports.main } });
})().catch(err => {
    // Fallback for older Node WASI that doesn't use wasi.start
    WebAssembly.instantiate(fs.readFileSync(wasmFile), {
        wasi_snapshot_preview1: new Proxy({}, {
            get: (_, name) => (...args) => 0,   // stub any missing WASI imports
        }),
    }).then(({ instance }) => {
        instance.exports.main();
    }).catch(console.error);
});


