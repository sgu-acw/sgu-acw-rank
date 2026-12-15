// @ts-nocheck
// Node runs the actual Pyright browser worker without requiring a browser or WASI runtime.
import assert from 'node:assert/strict'
import { test } from 'node:test'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { createRequire } from 'node:module'
import { Worker } from 'node:worker_threads'
import { packPyright } from './prepare-lsp.cjs'
import { pyrightInitializationOptions } from './pyright.ts'
import { DiagnosticGate } from './diagnostics-gate.ts'

const require = createRequire(import.meta.url)
const packageDir = name => path.dirname(require.resolve(`${name}/package.json`))
const temporary = t => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'sgu-pyright-'))
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }))
  return dir
}

test('packing replaces an old worker-only pack with complete, licensed standard-library stubs', t => {
  const out = temporary(t)
  fs.writeFileSync(path.join(out, 'pyright.worker.js'), 'old worker')
  fs.writeFileSync(path.join(out, 'stale.json'), '{}')
  packPyright({ out })
  const files = JSON.parse(fs.readFileSync(path.join(out, 'stdlib.json'), 'utf8'))
  assert.ok(Object.keys(files).length > 100)
  assert.ok(files['/typeshed/stdlib/collections/__init__.pyi'])
  assert.ok(files['/typeshed/stdlib/VERSIONS'])
  assert.ok(fs.statSync(path.join(out, 'typeshed.LICENSE')).size > 0)
  assert.equal(fs.existsSync(path.join(out, 'stale.json')), false)
  assert.doesNotThrow(() => pyrightInitializationOptions(files))
})

test('packing fails for missing or mismatched stubs instead of producing a worker-only pack', t => {
  const dir = temporary(t)
  const out = path.join(dir, 'output')
  const resolvePackage = name => name === 'pyright' ? dir : packageDir(name)
  assert.throws(() => packPyright({ out, resolvePackage }), /ENOENT/)
  assert.equal(fs.existsSync(out), false)
  fs.writeFileSync(path.join(dir, 'package.json'), JSON.stringify({ version: '0.0.0' }))
  assert.throws(() => packPyright({ out, resolvePackage }), /版本不一致/)
  fs.writeFileSync(path.join(dir, 'package.json'), fs.readFileSync(path.join(packageDir('pyright'), 'package.json')))
  assert.throws(() => packPyright({ out, resolvePackage }), /类型声明缺失/)
  assert.equal(fs.existsSync(out), false)
})

test('initialization rejects missing or corrupted builtin stubs before starting analysis', () => {
  for (const files of [undefined, null, [], {}, { '/typeshed/stdlib/builtins.pyi': '' }]) {
    assert.throws(() => pyrightInitializationOptions(files), /类型声明/)
  }
  const files = Object.fromEntries(['builtins.pyi', 'typing.pyi', 'typing_extensions.pyi', '_typeshed/__init__.pyi']
    .map(name => [`/typeshed/stdlib/${name}`, '# stub']))
  assert.throws(() => pyrightInitializationOptions({ ...files, '/bad.pyi': {} }), /类型声明/)
  const options = pyrightInitializationOptions(files)
  assert.equal(JSON.parse(options.files['/workspace/pyrightconfig.json']).typeshedPath, '/typeshed')
  assert.equal(files['/workspace/pyrightconfig.json'], undefined)
})

async function openPyright(t) {
  const out = packPyright({ out: temporary(t) })
  const files = JSON.parse(fs.readFileSync(path.join(out, 'stdlib.json'), 'utf8'))
  const worker = new Worker(new URL('./fixtures/pyright-node-worker.cjs', import.meta.url), {
    workerData: { bundle: path.join(out, 'pyright.worker.js') }, stdout: true, stderr: true,
  })
  t.after(() => worker.terminate())
  const pending = new Map()
  let nextId = 0
  const notify = (method, params) => worker.postMessage({ jsonrpc: '2.0', method, params })
  const rpc = (method, params) => new Promise((resolve, reject) => {
    const id = ++nextId
    pending.set(id, { resolve, reject })
    worker.postMessage({ jsonrpc: '2.0', id, method, params })
  })
  let onPublish = () => {}
  worker.on('message', message => {
    if (message.method && message.id !== undefined) {
      const result = message.method === 'workspace/configuration'
        ? message.params.items.map(item => item.section === 'python.analysis'
          ? { typeshedPaths: ['/typeshed'], typeCheckingMode: 'basic', diagnosticMode: 'openFilesOnly', autoImportCompletions: false }
          : {}) : null
      worker.postMessage({ jsonrpc: '2.0', id: message.id, result })
    } else if (message.method === 'textDocument/publishDiagnostics') {
      onPublish(message.params)
    } else if (pending.has(message.id)) {
      const entry = pending.get(message.id)
      pending.delete(message.id)
      if (message.error) entry.reject(new Error(message.error.message))
      else entry.resolve(message.result)
    }
  })
  worker.postMessage({ type: 'browser/boot', mode: 'foreground' })
  await rpc('initialize', {
    processId: null, rootUri: 'file:///workspace',
    capabilities: {
      workspace: { configuration: true },
      textDocument: { completion: { completionItem: { snippetSupport: false } }, publishDiagnostics: { versionSupport: true } },
    },
    initializationOptions: pyrightInitializationOptions(files),
  })
  notify('initialized', {})
  const uri = 'file:///workspace/main.py'
  return { rpc, notify, uri, setOnPublish: fn => { onPublish = fn } }
}

test('Pyright recognizes builtins and completes print while still reporting real undefined names', { timeout: 20000 }, async t => {
  const { rpc, notify, uri, setOnPublish } = await openPyright(t)
  let onDiagnostics, onError
  const diagnostics = new Promise((resolve, reject) => { onDiagnostics = resolve; onError = reject })
  setOnPublish(params => { if (params.uri === uri) onDiagnostics(params.diagnostics) })
  notify('textDocument/didOpen', { textDocument: {
    uri, languageId: 'python', version: 1,
    text: 'a = list(map(int, input().split()))\nprint(a, len(a), list(range(3)))\nprint(not_defined_yet)\n',
  } })
  const errors = await diagnostics
  assert.equal(errors.length, 1, JSON.stringify(errors))
  assert.equal(errors[0].code, 'reportUndefinedVariable')
  assert.match(errors[0].message, /not_defined_yet/)
  const completions = await rpc('textDocument/completion', {
    textDocument: { uri }, position: { line: 1, character: 3 }, context: { triggerKind: 1 },
  })
  assert.ok((Array.isArray(completions) ? completions : completions.items).some(item => item.label === 'print'))
})

test('diagnostic gate drops stale document versions, keeps newer ones, and times out empty', async () => {
  const gate = new DiagnosticGate()
  const stale = [{ message: '"r" is not defined' }]
  const fresh = [{ message: 'ok' }]
  gate.nextVersion() // didOpen v1
  const v2 = gate.nextVersion()
  gate.publish(v2, stale)
  assert.deepEqual(await gate.waitFor(v2, 100), stale)
  // 版本 1 是更早的分析结果：不能覆盖版本 2。
  gate.publish(1, fresh)
  assert.deepEqual(await gate.waitFor(v2, 100), stale)
  // 等版本 3 时，版本 2 的推送不能唤醒它。
  gate.publish(v2, stale)
  const v3 = gate.nextVersion()
  const waiting = gate.waitFor(v3, 200)
  setTimeout(() => gate.publish(v3, fresh), 20)
  assert.deepEqual(await waiting, fresh)
  // 一直等不到就返回空列表，而不是旧诊断。
  const v4 = gate.nextVersion()
  assert.deepEqual(await gate.waitFor(v4, 30), [])
  // 不回报版本号的服务器（clangd）：下一次 publish 就当当前结果。
  const versionless = new DiagnosticGate()
  versionless.publish(null, stale)
  const pendingVersionless = versionless.waitFor(versionless.nextVersion(), 200)
  setTimeout(() => versionless.publish(null, fresh), 20)
  assert.deepEqual(await pendingVersionless, fresh)
})

test('Pyright reports diagnostics tagged with the requested document version and stale versions are ignored', { timeout: 20000 }, async t => {
  const { notify, uri, setOnPublish } = await openPyright(t)
  const gate = new DiagnosticGate()
  let versions = []
  setOnPublish(params => {
    if (params.uri !== uri) return
    const version = typeof params.version === 'number' ? params.version : null
    versions.push(version)
    gate.publish(version, params.diagnostics ?? [])
  })
  const valid = 'from itertools import pairwise\n\nfor i in range(10):\n    print(i)\n'
  const typing = 'from itertools import pairwise\n\nfor i in r\n'
  notify('textDocument/didOpen', { textDocument: { uri, languageId: 'python', version: gate.nextVersion(), text: valid } })
  assert.deepEqual(await gate.waitFor(1, 5000), [])
  // 打字中途的旧版本先发出，紧接着发出纠正后的版本：旧版本必须被丢弃。
  const v2 = gate.nextVersion()
  notify('textDocument/didChange', { textDocument: { uri, version: v2 }, contentChanges: [{ text: typing }] })
  const v3 = gate.nextVersion()
  notify('textDocument/didChange', { textDocument: { uri, version: v3 }, contentChanges: [{ text: valid }] })
  const result = await gate.waitFor(v3, 5000)
  assert.deepEqual(result, [])
  assert.ok(versions.includes(v3))
  assert.ok(!versions.includes(null))
})
