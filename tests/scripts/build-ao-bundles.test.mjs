import assert from 'node:assert/strict'
import test from 'node:test'

import { parseArgs, TARGETS } from '../../scripts/build-ao-bundles.mjs'

test('parseArgs selects bundle targets', () => {
  assert.deepEqual(parseArgs(['node', 'script']), Object.keys(TARGETS))
  assert.deepEqual(parseArgs(['node', 'script', '--all']), Object.keys(TARGETS))
  assert.deepEqual(parseArgs(['node', 'script', '--target', 'resolver']), ['resolver'])
  assert.deepEqual(
    parseArgs(['node', 'script', '--target', 'resolver,other', '--target', 'third']),
    ['resolver', 'other', 'third']
  )
})

test('parseArgs rejects malformed arguments', () => {
  assert.throws(() => parseArgs(['node', 'script', '--target']), /requires value/)
  assert.throws(() => parseArgs(['node', 'script', '--unknown']), /Unknown arg/)
})
