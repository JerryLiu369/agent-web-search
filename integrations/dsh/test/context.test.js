import test from 'node:test'
import assert from 'node:assert/strict'
import {
  ANONYMOUS_KINDS, DEFAULT_QUEUE, KIND_CREDENTIAL_REF,
  KIND_DEFAULT_BASE_URL, KIND_LABEL, PROVIDER_KINDS,
} from '../lib/defaults.js'

test('Context is an optional keyed DSH provider without changing the enabled defaults', () => {
  assert.ok(PROVIDER_KINDS.indexOf('context') > PROVIDER_KINDS.indexOf('brave'))
  assert.equal(KIND_LABEL.context, 'Context')
  assert.equal(KIND_CREDENTIAL_REF.context, 'CONTEXT_DEV_API_KEY')
  assert.equal(KIND_DEFAULT_BASE_URL.context, 'https://api.context.dev/v1/web/search')
  assert.ok(!ANONYMOUS_KINDS.includes('context'))
  assert.deepEqual(DEFAULT_QUEUE.find(entry => entry.kind === 'context'),
    { kind: 'context', enabled: false, baseURL: '' })
  assert.deepEqual(DEFAULT_QUEUE.filter(entry => entry.enabled).map(entry => entry.kind),
    ['exa', 'parallel', 'ddgs'])
})
