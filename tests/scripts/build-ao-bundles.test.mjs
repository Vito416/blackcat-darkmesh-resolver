import test from 'node:test'
import assert from 'node:assert/strict'
import { parseArgs, TARGETS } from '../../scripts/build-ao-bundles.mjs'

test('parseArgs', async (t) => {
  const allTargets = Object.keys(TARGETS)

  await t.test('returns all targets by default when no arguments are passed', () => {
    const result = parseArgs(['node', 'script.mjs'])
    assert.deepEqual(result, allTargets)
  })

  await t.test('returns all targets when --all flag is passed', () => {
    const result = parseArgs(['node', 'script.mjs', '--all'])
    assert.deepEqual(result, allTargets)
  })

  await t.test('returns single target when --target is passed', () => {
    const result = parseArgs(['node', 'script.mjs', '--target', 'resolver'])
    assert.deepEqual(result, ['resolver'])
  })

  await t.test('returns multiple targets when --target is passed with comma-separated values', () => {
    const result = parseArgs(['node', 'script.mjs', '--target', 'resolver,other'])
    assert.deepEqual(result, ['resolver', 'other'])
  })

  await t.test('returns multiple targets when --target is passed multiple times', () => {
    const result = parseArgs(['node', 'script.mjs', '--target', 'resolver', '--target', 'other'])
    assert.deepEqual(result, ['resolver', 'other'])
  })

  await t.test('throws when --target is passed without a value', () => {
    assert.throws(
      () => parseArgs(['node', 'script.mjs', '--target']),
      { message: '--target requires value' }
    )
  })

  await t.test('throws when --target is passed with empty string', () => {
    assert.throws(
      () => parseArgs(['node', 'script.mjs', '--target', '   ']),
      { message: '--target requires value' }
    )
  })

  await t.test('throws for unknown arguments', () => {
    assert.throws(
      () => parseArgs(['node', 'script.mjs', '--unknown']),
      { message: 'Unknown arg: --unknown' }
    )
  })

  await t.test('prints help and exits when -h is passed', () => {
    const originalExit = process.exit
    const originalLog = console.log
    let exitCode = null
    const logs = []

    process.exit = (code) => {
      exitCode = code
      throw new Error('exit')
    }
    console.log = (msg) => logs.push(msg)

    try {
      assert.throws(
        () => parseArgs(['node', 'script.mjs', '-h']),
        { message: 'exit' }
      )
      assert.equal(exitCode, 0)
      assert.ok(logs.some(log => log.includes('Usage:')))
    } finally {
      process.exit = originalExit
      console.log = originalLog
    }
  })

  await t.test('prints help and exits when --help is passed', () => {
    const originalExit = process.exit
    const originalLog = console.log
    let exitCode = null
    const logs = []

    process.exit = (code) => {
      exitCode = code
      throw new Error('exit')
    }
    console.log = (msg) => logs.push(msg)

    try {
      assert.throws(
        () => parseArgs(['node', 'script.mjs', '--help']),
        { message: 'exit' }
      )
      assert.equal(exitCode, 0)
      assert.ok(logs.some(log => log.includes('Usage:')))
    } finally {
      process.exit = originalExit
      console.log = originalLog
    }
  })
})
