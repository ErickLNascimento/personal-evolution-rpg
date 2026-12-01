const { test } = require('node:test');
const assert = require('node:assert/strict');
const { profileErrorKey } = require('./profileErrors.ts');

test('visual oficial desligado (PR050) explica que é preciso trocar a roupa', () => {
  assert.equal(profileErrorKey('PR050'), 'apiErrors.officialLookOff');
});

test('os outros erros continuam com as mensagens de antes', () => {
  assert.equal(profileErrorKey('22023'), 'apiErrors.timeZone');
  assert.equal(profileErrorKey('23514'), 'apiErrors.invalidValue');
  assert.equal(profileErrorKey('PR010'), 'apiErrors.pathLocked');
  assert.equal(profileErrorKey('PR007'), 'apiErrors.titleLocked');
  assert.equal(profileErrorKey('XX000'), 'apiErrors.save');
  assert.equal(profileErrorKey(undefined), 'apiErrors.save');
});
